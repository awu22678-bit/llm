# LLM-Trace：Codex Cloud 准备副本

此文件夹是从 `F:\llm_trace_exp` 整理出的上云副本，已推送至私有 GitHub 仓库 `awu22678-bit/llm`，供配置 Codex Cloud 环境使用。它不是原项目的自动同步目录；Codex Cloud 环境的发布状态需要另行核验。

当前副本包含论文、LaTeX 源文件、实验代码与结果、图表、审稿修改记录、研究笔记等。主要入口为 `README.md`、`ISPEC2026_LLM_Trace_Camera_Ready.pdf`、`ISPEC2026_LLM_Trace_LaTeX_Submission.zip`、`llncs_submit/`、`4.2/`–`4.6 reality data/`。`outputs/` 和 `report/` 中发现与本项目无关的个人申请材料，已排除在 Git 暂存内容之外。

出于凭据保护、体积和研究数据边界，当前副本**不包含** `deepseek_api.txt`、`pilot/keys/id_rsa`、约 5.2 GB 的原始 `unified.jsonl`、依赖缓存及临时目录。因此，“所有资源”尚不能按字面承诺已经在 Codex Cloud 可用。原始日志已包含在本机的 `cloud_export/LLM-Trace_完整研究资料_20261028.tar.gz` 归档中，但该归档也尚未上传到 Codex Cloud。

下一步需要：在 Codex 中选择 `Work in > Cloud > Create environment`，选中私有仓库 `awu22678-bit/llm`，完成设置并发布。发布后在手机端 ChatGPT/Codex 中选择该 Cloud 环境访问项目。不要把真实密钥提交到 Git 仓库。
