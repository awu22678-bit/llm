# LLM-Trace：Codex Cloud 准备副本

此文件夹是从 `F:\llm_trace_exp` 整理出的上云副本，已推送至私有 GitHub 仓库 `awu22678-bit/llm`。Codex Cloud 环境 `llm` 已发布并可在新任务中选择。它不是原项目的自动同步目录；本机后续修改需要重新提交并推送。

当前副本包含论文、LaTeX 源文件、实验代码与结果、图表、审稿修改记录、研究笔记等。主要入口为 `README.md`、`ISPEC2026_LLM_Trace_Camera_Ready.pdf`、`ISPEC2026_LLM_Trace_LaTeX_Submission.zip`、`llncs_submit/`、`4.2/`–`4.6 reality data/`。`outputs/` 和 `report/` 中发现与本项目无关的个人申请材料，已排除在 Git 暂存内容之外。

约 5.2 GB 的原始 `unified.jsonl` 不在展开的代码树中；它与研究文件一起收录于 `assets/LLM-Trace_研究资料含原始日志_20261028.tar.gz`，通过 Git LFS 保存。该归档不包含与论文无关的个人申请材料。`deepseek_api.txt`、`pilot/keys/id_rsa`、依赖缓存及临时目录未上传。归档的 SHA-256 和内容边界见 `assets/README.md`。

在手机端 ChatGPT/Codex 中选择 Cloud 环境 `llm` 即可使用研究项目。云端初始环境已验证离线测试；归档需要通过 Git LFS 获取并按需解压。不要把真实密钥提交到 Git 仓库。
