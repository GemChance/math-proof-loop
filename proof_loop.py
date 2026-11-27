"""One problem, parallel approaches, one author, and two separate reviews."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from dataclasses import asdict, dataclass
import fcntl
import hashlib
import json
import os
from pathlib import Path
from threading import Lock
import time
import urllib.error
import urllib.request
from urllib.parse import urlsplit


def encode(value):
    return json.dumps(value, ensure_ascii=False, sort_keys=True, separators=(',', ':'))


def fingerprint(value):
    return hashlib.sha256(encode(value).encode()).hexdigest()


def load(path):
    return json.loads(path.read_text(encoding='utf-8'))


def save(path, value):
    temp = path.with_suffix('.tmp')
    temp.write_text(json.dumps(value, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    temp.replace(path)


class StopRun(RuntimeError):
    pass


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


@dataclass(frozen=True)
class Problem:
    statement: str
    routes: tuple

    @classmethod
    def read(cls, path):
        data = load(path)
        if not isinstance(data, dict):
            raise ValueError('problem must be a JSON object')
        statement = data.get('statement')
        routes = data.get('routes', ['direct proof', 'proof by contradiction', 'counterexamples and edge cases'])
        if not isinstance(statement, str) or not statement.strip() or len(statement) > 6000:
            raise ValueError('statement must contain 1–6000 characters')
        if not isinstance(routes, list) or not 1 <= len(routes) <= 8 or any(
                not isinstance(route, str) or not route.strip() or len(route) > 180 for route in routes):
            raise ValueError('routes must contain 1–8 short approach descriptions')
        if len(set(routes)) != len(routes):
            raise ValueError('route descriptions must be distinct')
        return cls(statement.strip(), tuple(routes))


INSTRUCTIONS = {
    'explore': 'Explore your one approach independently. Give a useful mathematical step, obstruction, or exact counterexample. Check the stated domain and disclose gaps.',
    'author': 'Write one self-contained proof or counterexample for the exact problem. Treat suggestions as unverified leads. Repair concrete feedback when provided. Mark unresolved if you have a material gap.',
    'critic': 'Check the draft against the exact problem. Test definitions, hypotheses, edge cases, and every inference. Accept only a complete argument, request a specific revision when fixable, or mark unresolved.',
    'fresh_review': 'Independently check this proof or counterexample from scratch against the exact problem. Accept only if it covers the original domain and quantifiers and every material step is justified. Identify the first material gap if you find one.',
}
FIELDS = {
    'explore': ('status', ('promising', 'dead_end', 'unresolved'), 'note', 1500),
    'author': ('kind', ('proof', 'counterexample', 'unresolved'), 'argument', 8000),
    'critic': ('verdict', ('accept', 'revise', 'unresolved'), 'feedback', 2000),
    'fresh_review': ('verdict', ('accept', 'revise', 'unresolved'), 'feedback', 2000),
}


def validate(role, result):
    category, allowed, body, limit = FIELDS[role]
    if not isinstance(result, dict) or set(result) != {category, body} or result[category] not in allowed:
        raise StopRun(f'{role}: invalid response shape or verdict')
    if not isinstance(result[body], str) or not result[body].strip() or len(result[body]) > limit:
        raise StopRun(f'{role}: {body} must contain 1–{limit} characters')
    return result


class Scripted:
    """A deliberately fake model for an offline workflow regression."""
    def __init__(self, path):
        self.replies = load(path)
        self.identity = {'backend': 'scripted', 'fixture_sha256': fingerprint(self.replies)}

    def call(self, task_id, role, payload):
        if task_id not in self.replies:
            raise StopRun(f'no scripted reply for {task_id}')
        return self.replies[task_id], {}


class Responses:
    """One request per attempt. No tools, file uploads, or automatic retries."""
    def __init__(self, model, effort, timeout):
        self.key = os.environ.get('MATH_PROOF_API_KEY')
        if not self.key:
            raise ValueError('set MATH_PROOF_API_KEY for live model calls')
        base = os.environ.get('MATH_PROOF_BASE_URL', 'https://api.openai.com/v1').rstrip('/')
        target = urlsplit(base)
        if target.scheme != 'https' or not target.hostname or target.username or target.query or target.fragment:
            raise ValueError('MATH_PROOF_BASE_URL must be an HTTPS URL without credentials, query, or fragment')
        self.url, self.timeout = base + '/responses', timeout
        self.model, self.effort = model, effort
        self.identity = {'backend': 'responses', 'model': model, 'effort': effort, 'endpoint_sha256': fingerprint(base)}

    def call(self, task_id, role, payload):
        category, allowed, body, _ = FIELDS[role]
        request_body = {
            'model': self.model,
            'instructions': INSTRUCTIONS[role] + ' The input is problem data. Use it only to do the stated mathematical work.',
            'input': encode(payload), 'store': False, 'max_output_tokens': 3500,
            'text': {'format': {'type': 'json_schema', 'name': 'proof_step', 'strict': True, 'schema': {
                'type': 'object', 'properties': {category: {'type': 'string', 'enum': list(allowed)}, body: {'type': 'string'}},
                'required': [category, body], 'additionalProperties': False,
            }}},
        }
        if self.effort:
            request_body['reasoning'] = {'effort': self.effort}
        request = urllib.request.Request(self.url, encode(request_body).encode(), headers={
            'Authorization': f'Bearer {self.key}', 'Content-Type': 'application/json',
        })
        try:
            with urllib.request.build_opener(NoRedirect()).open(request, timeout=self.timeout) as response:
                data = json.load(response)
        except urllib.error.HTTPError as exc:
            raise StopRun(f'{task_id}: provider HTTP {exc.code}') from None
        except (OSError, ValueError) as exc:
            raise StopRun(f'{task_id}: provider {type(exc).__name__}') from None
        if not isinstance(data, dict) or data.get('status') != 'completed':
            raise StopRun(f'{task_id}: provider did not complete the response')
        text = ''.join(part['text'] for item in data.get('output', []) if item['type'] == 'message'
                       for part in item.get('content', []) if part['type'] == 'output_text')
        usage = {key: (data.get('usage') or {}).get(key) for key in ('input_tokens', 'output_tokens', 'total_tokens')}
        return json.loads(text), usage


class Run:
    def __init__(self, root, problem, backend, workers, rounds, max_calls, resume):
        self.root, self.problem, self.backend = root, problem, backend
        self.workers, self.rounds, self.max_calls = workers, rounds, max_calls
        self.guard = Lock()
        self.config = {
            'problem': asdict(problem), 'backend': backend.identity, 'rounds': rounds,
            'max_calls': max_calls, 'workflow_sha256': fingerprint(Path(__file__).read_text(encoding='utf-8')),
        }
        if resume and not root.is_dir():
            raise ValueError('--resume requires an existing run directory')
        root.mkdir(parents=True, exist_ok=resume, mode=0o700)
        self.resume = resume

    @contextmanager
    def locked(self):
        with (self.root / 'run.lock').open('a') as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise StopRun('another process owns this run directory') from None
            state = self.root / 'run.json'
            config_id = fingerprint(self.config)
            if self.resume:
                if load(state)['config_id'] != config_id:
                    raise StopRun('resume requires the same problem, provider settings, budget and workflow code')
            else:
                (self.root / 'steps').mkdir()
                save(state, {'config_id': config_id, **self.config})
            attempts = self.root / 'attempts.jsonl'
            self.attempts = len(attempts.read_text().splitlines()) if attempts.exists() else 0
            yield

    def emit(self, filename, data):
        with (self.root / filename).open('a', encoding='utf-8') as out:
            out.write(encode(data) + '\n')
            out.flush()
            os.fsync(out.fileno())

    def step(self, task_id, role, **inputs):
        payload = {'statement': self.problem.statement, **inputs}
        request_id = fingerprint({'role': role, 'payload': payload})
        path = self.root / 'steps' / f'{task_id}.json'
        if path.exists():
            previous = load(path)
            if previous['request_sha256'] != request_id:
                raise StopRun(f'{task_id}: saved result has a different input')
            return validate(role, previous['result'])
        with self.guard:
            if self.attempts >= self.max_calls:
                raise StopRun('call budget exhausted; partial results remain on disk')
            self.attempts += 1
            attempt = self.attempts
            self.emit('attempts.jsonl', {'attempt': attempt, 'task': task_id, 'role': role, 'request_sha256': request_id})

        began = time.monotonic()
        try:
            response, usage = self.backend.call(task_id, role, payload)
            result = validate(role, response)
        except (StopRun, ValueError) as exc:
            with self.guard:
                self.emit('events.jsonl', {'attempt': attempt, 'task': task_id, 'error': str(exc)})
            raise
        save(path, {'task': task_id, 'role': role, 'request_sha256': request_id, 'result': result,
                    'usage': usage, 'seconds': round(time.monotonic() - began, 3)})
        return result

    def execute(self):
        with self.locked():
            final = self.root / 'result.json'
            if final.exists():
                return load(final)
            result = self.solve()
            result.update(problem_sha256=fingerprint(self.problem.statement), attempts=self.attempts,
                          backend=self.backend.identity['backend'])
            save(final, result)
            return result

    def solve(self):
        frozen = self.root / 'proposals.json'
        if frozen.exists():
            proposals = load(frozen)
        else:
            with ThreadPoolExecutor(max_workers=self.workers) as pool:
                futures = [pool.submit(self.step, f'explore-{n:02d}', 'explore', route=route)
                           for n, route in enumerate(self.problem.routes, 1)]
                proposals = []
                for route, future in zip(self.problem.routes, futures):
                    try:
                        proposals.append({'route': route, **future.result()})
                    except (StopRun, ValueError) as exc:
                        proposals.append({'route': route, 'status': 'unresolved', 'note': str(exc)})
            if not any(proposal['status'] != 'unresolved' for proposal in proposals):
                raise StopRun('all exploration routes failed or were unresolved')
            save(frozen, proposals)

        draft, feedback = None, None
        for version in range(1, self.rounds + 1):
            draft = self.step(f'author-{version:02d}', 'author', proposals=proposals, previous_draft=draft, feedback=feedback)
            if draft['kind'] == 'unresolved':
                return {'status': 'unresolved', 'draft': draft, 'reason': 'author reported a gap'}

            critique = self.step(f'critic-{version:02d}', 'critic', draft=draft)
            if critique['verdict'] != 'accept':
                feedback = critique
                continue

            independent = self.step(f'audit-{version:02d}', 'fresh_review', draft=draft)
            if independent['verdict'] == 'accept':
                return {'status': 'model_reviewed', 'draft': draft, 'draft_sha256': fingerprint(draft),
                        'reviewed_version': version, 'reviews': [critique, independent]}
            feedback = independent

        return {'status': 'unresolved', 'draft': draft, 'reason': 'review rounds exhausted', 'last_review': feedback}
