# 复现实录

## 复现范围

选用 [ProofCouncil §2.1](https://arxiv.org/html/2607.09474v1#S2.SS1) 的核心流程。一个作者写作和修订，Critic 检查当前稿，新审查会话复核候选终稿。公开演示题选用上游 `smoke-002-sqrt2-classic` 的核心命题，即 √2 是无理数。这个已知命题适合把流程回归、一次实际模型运行和形式检查分别做实。基准分数和开放题发现需要另外评估。

## 上游对照

固定上游版本 [`1fcd5e51df23a3e458048da8c3b51da3a739ca50`](https://github.com/eth-sri/proof-council/tree/1fcd5e51df23a3e458048da8c3b51da3a739ca50)，直接运行上游的 Author–Critic、断点续做和并行分支测试。测试运行了上游工作流，模型响应和个别外部组件由上游自己的测试夹具提供。

本地实测 **4 项通过**。

```bash
git clone https://github.com/eth-sri/proof-council.git
cd proof-council
git checkout 1fcd5e51df23a3e458048da8c3b51da3a739ca50
uv sync
uv run pytest -q \
  tests/test_ac_resume.py::ACResumeTests::test_visual_author_critic_preset_runs_real_loop_blocks \
  tests/test_ac_resume.py::ACResumeTests::test_checkpoint_after_author_resumes_at_same_round_review \
  tests/test_parallel_solve_verify_improve.py
```

## 本仓库的结果

| 检查 | 实际结果 | 核查对象 |
|---|---|---|
| 离线演示 | 8 步，第二版通过，原配置续跑没有新增调用 | 首版只证明分子为偶数，收到 `revise`，修改后通过独立复核。 |
| 本地回归 | 5 项通过 | 核对独立审查的输入、审查否决、调用上限、原题绑定和中断续做。 |
| 真实模型 | GPT‑6.1‑Sol，`medium`，6 次请求，约 24 秒 | 三条独立探索，各一份作者稿、初审、终审，两次审查均接受第一版。 |
| Lean | 4.35.0，`MathProofLoop.sqrt_two_irrational` 编译通过 | 核查精确命题 `Irrational (Real.sqrt 2)`，复用 Mathlib 已有定理。 |

真实模型报告输入 **1,764** token、输出 **1,228** token。用的是如下命令，兼容网关和密钥在环境变量中配置。本次记录只代表这道已知题在上述设置下的一次观测。

```bash
python3 main.py examples/sqrt2.json --model gpt-6.1-sol --effort medium \
  --out runs/release-live --rounds 2 --max-calls 9
```

文字证明的核心是：假设 √2 等于最简正分数 \(a/b\)，由 \(a^2=2b^2\) 得出 \(a\) 为偶数，代回再得出 \(b\) 也为偶数。两者有公因子 2，和最简分数假设矛盾。

### 复核 Lean 命题

安装 `elan` 和 `lake` 后，在 `proofs` 目录按固定版本获取依赖并编译：

```bash
cd proofs
lake update
lake exe cache get
lake env lean SqrtTwo.lean
```

本次复用了同版本的本地 Mathlib 缓存。内核报告的公理为 `propext`、`Classical.choice` 和 `Quot.sound`，没有 `sorryAx`。这是对原题的单独形式化证据。上面的两次模型审查检查的是文字论证。

## 和原框架的对应关系

- ProofCouncil 的作者、审查者和新审查会话保留为主线。探索组先独立提供思路，由一位作者维护最终证明。
- 取自论文试跑的经验是局部派工、冻结移交版本、留存失败、按需读取材料和单独核验证据。这里用请求指纹、调用记录、阶段产物与续接限制实现。
- 仓库采用独立实现。上游代码按链接取得。脚本回复属于本仓库的演示，真实题目和运行目录由使用者自己保管。
