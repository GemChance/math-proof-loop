# Math Proof Loop

一个可以本地运行的多 Agent 数学解题流程。给它一道题，先让几个 Agent 独立找路线，再由一位作者写证明、一位审查者指出漏洞，最后用新会话对照原题复核最终版本。每一步有独立的记录和可复用的结果。

Read the [English quick start](docs/quickstart-en.md).

## 一分钟跑通

需要 Python 3.11 或更新版本，支持 macOS 和 Linux。这个演示使用脚本答案，无需安装依赖或配置 API。

```bash
python3 main.py examples/sqrt2.json \
  --scripted examples/sqrt2-scripted.json --out runs/demo
```

演示中的第一版推导只证明分子为偶数就宣称矛盾。审查者指出漏洞，作者补证分母也为偶数。新审查会话只收到**原题和修订后的证明**。可以在 `runs/demo/steps/` 对照 `author-01`、`critic-01`、`author-02` 和 `audit-02`；最终结果在 `runs/demo/result.json`。原题是 ProofCouncil 的公开演示题，脚本回复由本仓库编写。

## 论文案例

[AI 质量付款的证明案例](examples/quality-payment/)研究平台最优报价何时让网站增产却少赚。案例提供可运行的题面、完整证明、Lean 和 SymPy 核验，以及 App 蜂群与公开脚本的实测记录。

## 换成自己的题

在本机设置 `MATH_PROOF_API_KEY`。如使用兼容服务，设置 `MATH_PROOF_BASE_URL` 为它的 HTTPS `/v1` 地址。复制 `examples/sqrt2.json`，更换其中的题目，可选地列出几条希望独立尝试的数学路线。

```bash
python3 main.py examples/sqrt2.json --model YOUR_MODEL \
  --out runs/live --workers 3 --rounds 2 --max-calls 9
```

推理服务支持时可以加 `--effort medium`。每次请求最多生成 3,500 个 token。`--max-calls` 统计每次尝试，服务报错也计入。API 不自动重试。用原命令加 `--resume` 可以接续中断的任务，复用结果前核对题目、代码、工作版本和请求指纹。准备重新探索时用新的输出目录。

## 从论文复现带过来的做法

| 环节 | 这里怎么处理 |
|---|---|
| 探索 | 共享同一道题，每条路线只看自己的任务。允许只找到反例、障碍或一个有用的引理。 |
| 改稿 | 一位作者维护当前证明。审查者给出具体缺口，下一轮按缺口修订。 |
| 独立验题 | 新审查会话用原题和当前证明，单独检查定义、假设、量词和推理。拒绝可以阻止发布为已审版本。 |
| 续做 | 固定已经移交给作者的探索结果。保存尝试、失败和通过的版本。局部任务只接收当前步骤所需的材料。 |

`model_reviewed` 表示两次模型审查接受同一版文字证明。`unresolved` 表示在本轮仍有缺口。数学形式化有单独的证据。示例里的 [Lean 文件](proofs/SqrtTwo.lean) 通过 Mathlib 检查 √2 是无理数这个精确命题。模型输出作为文本保存。

实现参考了 [ProofCouncil 的公开论文 §2](https://arxiv.org/html/2607.09474v1#S2) 和 [开源实现](https://github.com/eth-sri/proof-council)。具体复现命令、测试范围和结果见[复现实录](docs/reproduction.md)。
