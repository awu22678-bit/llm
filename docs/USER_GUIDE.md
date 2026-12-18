# LLM-Trace 用户使用说明书

本说明书适用于 LLM-Trace 离线研究复现版。软件著作权登记对应的 Web 界面和原始说明书请见[软著与复试说明](SOFTWARE_COPYRIGHT.md)。

## 1. 安装

解压复现包，在包含 `README.md` 的目录打开终端。建议使用 Python 3.11–3.14，交付时用 Python 3.14 验证。以下命令以 Windows PowerShell 为例。安装完依赖后，下面的演示无需 API 密钥、网络、数据库、GPU 或真实日志。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

macOS 或 Linux 用户改用 `.venv/bin/python`。

## 2. 演示一条可回查的溯源路径

```powershell
.\.venv\Scripts\python.exe -m camera_ready.run_canonical --run-id interview-selfcheck
```

打开 `camera_ready/artifacts/runs/interview-selfcheck/prediction.json`，在 `path_nodes` 中查看从 `start` 经 `semantic` 到 `alert` 的路径。打开同目录下的 `evaluation/metrics.json` 查看边级指标。此自检由四节点演示图和手工设定分数驱动，可解释代码如何从多个可达路径中选择一条。

## 3. 演示 RAG 如何提供规则依据

```powershell
.\.venv\Scripts\python.exe -X utf8 -m camera_ready.policy_context --target sql --intent "查询财务部已锁定账号" --mode full
.\.venv\Scripts\python.exe -X utf8 -m camera_ready.policy_context --target sql --intent "查询财务部已锁定账号" --mode schema-only
.\.venv\Scripts\python.exe -X utf8 -m camera_ready.policy_context --target splunk --intent "查询某账号的文件上传记录" --mode full
```

输出里的 `retrieved_rule` 是选中的规则，`system_prompt` 和 `user_prompt` 是组装结果。SQL 完整模式会选中锁定账号规则，要求用状态列匹配并按部门过滤。仅 schema 模式仍提供字段列表，`retrieved_rule` 为 `null`。示例输出提示词，供读者查看规则怎样传给生成环节，工具本身不会运行查询。

## 4. 跑基准并核对结果

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s camera_ready/tests
.\.venv\Scripts\python.exe -m camera_ready.run_canonical --run-id interview-replay --mode synthetic-offline --noise-ratio 3000 --shuffle-trials 1000 --score-table camera_ready/artifacts/score_tables/binary-rho3000-from-legacy-20260908T0940/score_table.json
```

在 `camera_ready/artifacts/runs/interview-replay/results/` 中查看 `summary.json` 的汇总、`per_campaign.csv` 的逐场景结果及 `full_result.json` 中的 `api_calls` 和 `shuffle_summary`。期望三种确定性基线的边级 Micro-F1 为 0.88，冻结分数方案为 0.92，模型 API 调用为 0。1,000 次置换给出约 0.054 的单侧经验 p 值。演示时可用 10 次置换缩短等待，完整统计以 1,000 次为准。

## 5. 常见问题

| 现象 | 处理 |
| --- | --- |
| 找不到 `camera_ready` | 切换到包含 `README.md` 的项目根目录再运行 |
| 找不到 NetworkX 或 NumPy | 用运行项目的同一个 Python 环境安装 `requirements.txt` |
| 运行 ID 已存在 | 换一个新的 `--run-id`，保留旧运行的结果 |
| 分数表缺失或指纹覆盖不全 | 使用包内原始表和 `--noise-ratio 3000`，恢复改动过的输入后重试 |
| Windows 终端中文异常 | 保留示例中的 `-X utf8`，确认终端支持 UTF-8 |

深入阅读[技术文档](TECHNICAL.md)，可了解算法、历史评测口径和 RAG 单因素实验的设计。
