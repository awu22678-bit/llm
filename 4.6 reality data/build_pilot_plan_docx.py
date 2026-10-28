# -*- coding: utf-8 -*-
from pathlib import Path
from docx import Document
from docx.shared import Pt, Cm
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

OUT = Path(__file__).resolve().parent / "MiniRange_Engineering_Pilot_Full_Plan.docx"


def _set_run_font(run, size=11, bold=False, name="宋体"):
    run.bold = bold
    run.font.size = Pt(size)
    run.font.name = name
    r = run._element
    rPr = r.get_or_add_rPr()
    rFonts = rPr.get_or_add_rFonts()
    rFonts.set(qn("w:ascii"), "Times New Roman")
    rFonts.set(qn("w:hAnsi"), "Times New Roman")
    rFonts.set(qn("w:eastAsia"), name)


def h(doc, text, level=1):
    p = doc.add_heading(text, level=level)
    for run in p.runs:
        _set_run_font(run, size=14 if level == 1 else 12, bold=True, name="黑体")
    return p


def p(doc, text, size=11, bold=False):
    para = doc.add_paragraph()
    run = para.add_run(text)
    _set_run_font(run, size=size, bold=bold)
    para.paragraph_format.space_after = Pt(6)
    para.paragraph_format.line_spacing = 1.25
    return para


def bullet(doc, text, size=11):
    para = doc.add_paragraph(style="List Bullet")
    para.clear()
    run = para.add_run(text)
    _set_run_font(run, size=size)
    return para


def table(doc, headers, rows):
    t = doc.add_table(rows=1 + len(rows), cols=len(headers))
    t.style = "Table Grid"
    for i, htxt in enumerate(headers):
        cell = t.rows[0].cells[i]
        cell.text = ""
        run = cell.paragraphs[0].add_run(htxt)
        _set_run_font(run, size=10, bold=True)
        shd = OxmlElement("w:shd")
        shd.set(qn("w:fill"), "D9E2F3")
        cell._tc.get_or_add_tcPr().append(shd)
    for ri, row in enumerate(rows):
        for ci, val in enumerate(row):
            cell = t.rows[ri + 1].cells[ci]
            cell.text = ""
            run = cell.paragraphs[0].add_run(str(val))
            _set_run_font(run, size=9)
    doc.add_paragraph()
    return t


def build():
    doc = Document()
    for sec in doc.sections:
        sec.top_margin = Cm(2.2)
        sec.bottom_margin = Cm(2.2)
        sec.left_margin = Cm(2.5)
        sec.right_margin = Cm(2.5)

    title = doc.add_paragraph()
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = title.add_run("LLM-Trace Mini-Range Engineering Pilot\n完整修改方案（v2 定稿冻结版）")
    _set_run_font(r, size=18, bold=True, name="黑体")

    sub = doc.add_paragraph()
    sub.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = sub.add_run("合成主表冻结｜长窗背景噪声｜L1优先+受限软边｜机制级OOD｜审稿防御闭环")
    _set_run_font(r, size=11)

    meta = doc.add_paragraph()
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = meta.add_run("目录：4.6 reality data｜定位：ISPEC Practice 外挂证据｜含新一轮意见裁决")
    _set_run_font(r, size=10)

    # ---- 0 ----
    h(doc, "0. 一句话决策", 1)
    p(doc, "定稿阶段冻结合成主表；仅做 Mini-Range Engineering Pilot（n=3）。"
      "单机 compose 真采 → 统一 JSON 时间戳 → ≥1h 摄入窗（攻击前后长周期良性）→ "
      "L1 会话硬因果优先连边 + 仅在 DETACH_TRIGGER 下受限软边 → "
      "共享咽喉并发 + P2 近邻下毒 → P3 机制级 OOD（Web 目录暂存外传）→ 独立评测与可证归因。")
    p(doc, "铁律：LLM 不补无依据的因果；默认可丢 FN 的脱离链，不可为降 FN 退回全局「时间+用户」笛卡尔拼边。", bold=True)

    # ---- 新意见裁决 ----
    h(doc, "1. 新一轮修改意见：是否采纳（核心裁决）", 1)

    h(doc, "1.1 意见A：4分钟窗太短 → 拉长至1–2小时 + 长周期背景噪声", 2)
    p(doc, "可采纳性：高（方向必须采纳；尺度取收敛值）。", bold=True)
    p(doc, "优：±2min 微观切片上 |V|/|E| 过小，审稿人会说 Captain/规则就够，削弱 LLM 降噪叙事；"
      "攻击前后拉长良性周期，才能体现闭包路径膨胀，与论文咽喉卖点同向。")
    p(doc, "纠偏：不必教条「必须 2 小时」。与主实验因果窗 Δt≤3600s 对齐更稳。"
      "采纳标准：摄入窗 ≥60min；良性在攻击前 ≥30min 启动、攻击后 ≥15min 仍跑；攻击本体仍可数分钟。"
      "区分「摄入窗」（拉日志）与「单边因果判定窗」（连边/评分），避免把 2h 全图无差别全连接。")
    table(doc, ["项", "裁决"],
          [["拉长摄入窗+前后背景噪声", "必须采纳"],
           ["强制满 2h", "不强制；默认 60–90min，资源够可到 2h"],
           ["攻击剧本本身拖成 2h", "不采纳；攻击链保持可标注的短剧本"]])

    h(doc, "1.2 意见B：硬因果绝对化 → Hybrid Fallback 防 LotL 断链", 2)
    p(doc, "可采纳性：中（问题真；原改法过宽，需收窄）。", bold=True)
    p(doc, "优：纯 L1 在 nohup/at/crontab 脱离后会 FN；若构图阶段丢边，LLM 永远看不到候选——批评成立。")
    p(doc, "险：若回退成普遍「严格时间窗+用户」软边，等于撤回此前「禁止裸时间窗拼边」护城河，"
      "hub 上再次假全连接，审稿人改杀「LLM 在补因果」。")
    p(doc, "裁决：采纳「受限混合后备」，拒绝「全局时间+用户兜底」。", bold=True)
    bullet(doc, "默认：仅 L1 硬边。")
    bullet(doc, "仅当图中已存在 DETACH_TRIGGER 事件（crontab/at 写入、显式 nohup/disown、systemd timer 安装等预声明类）时，"
          "允许 trigger→后续同 user/同 host、Δt 内、无 L1 链的候选软边，边标记 edge_type=soft。")
    bullet(doc, "无 trigger 的孤立节点：保持孤立，计入 coverage_gap/FN，正文承认识限——不手工缝合。")
    bullet(doc, "P1/P2 默认不使用进程脱离；若演示脱离，单开可控片段并披露 soft 边比例。")
    p(doc, "针对审稿追问「crontab 断链如何缝合？」的标准答法见 §1.4。")

    h(doc, "1.3 意见C：P3 仅词法 OOD → 升级机制级 OOD", 2)
    p(doc, "可采纳性：高（采纳升级；仍禁止零样本夸大）。", bold=True)
    p(doc, "优：wget/--post-file、/dev/tcp 易被说成同义词替换，更新 SIEM 词库即可。")
    p(doc, "采纳：P3 外传改为机制级——敏感包经 tar 后 mv/cp 至本机 Web 公开目录（如 /var/www/html/assets/），"
      "无显式出站工具边；风险在「可被外部拉取的暂存」。action 可映射 file_transfer 或新增 stage_to_public_web（须在 spec 预声明）。")
    p(doc, "正文仍只称「未见机制变体迁移探针」，禁止「零样本泛化已证明」。")

    h(doc, "1.4 专题：crontab/进程脱离时 build_pilot_graph 如何缝合", 2)
    p(doc, "流水线固定三态，禁止第四种「人工补边进论文」：")
    table(doc,
          ["情形", "构图行为", "LLM 角色", "论文表述"],
          [
              ["L1 链完整", "只建 hard 边", "语义剪枝", "主路径"],
              ["存在 DETACH_TRIGGER + 后续同用户作业", "建 soft 边（带 trigger_id, Δt, 规则版本）", "对 soft 边打分裁决", "披露 soft 占比与规则"],
              ["无 trigger 的孤立恶意节点", "不连边；节点仍 ingested", "看不到该攻击边→记 FN/coverage_gap", "承认识限，非静默丢弃事件"],
          ])
    p(doc, "要点：孤立节点仍进入 events（全量摄入）；缺的是边不是事件。缝合必须可复现、可计数，不能靠分析师记忆。")

    h(doc, "1.5 综合裁决表（含历史意见）", 2)
    table(doc,
          ["意见", "裁决", "关键动作"],
          [
              ["会话锚点 / 禁止裸时间窗拼边", "必须采纳", "L1 corr 硬连边；LLM 视图可降维"],
              ["P2 近邻路径下毒", "采纳设计；拒神 Case 门禁", "近邻混淆；允许失败写局限"],
              ["F1 折损叙事", "半采纳", "可证归因 + 工时托底；对齐降 FP"],
              ["统一日志管道", "建议采纳", "JSON + 宿主机时间戳"],
              ["拉长窗+背景噪声（新A）", "必须采纳（收敛尺度）", "摄入≥60min；前≥30min 良性"],
              ["Hybrid Fallback（新B）", "收窄采纳", "仅 DETACH_TRIGGER 触发 soft 边"],
              ["P3 机制级 OOD（新C）", "采纳", "Web 目录暂存外传；不宣零样本"],
              ["真实 SOC / 零样本已证明", "禁止", "Mini-Range Pilot 措辞"],
          ])

    # ---- 约束 ----
    h(doc, "2. 总约束（全程不可破）", 1)
    table(doc,
          ["ID", "约束"],
          [
              ["C1", "不改 generate_dataset；不覆盖主实验 CSV / llm_trace_cache.json"],
              ["C2", "Pilot 落在 4.6 reality data/"],
              ["C3", "解析禁止红队命令白名单过滤；is_attack 仅后验标注"],
              ["C4", "共享 hub 高出入度门禁；否则重做流量"],
              ["C5", "称 Mini-Range Engineering Pilot (n=3)；禁真实SOC/大规模验证/零样本已证明"],
              ["C6", "同引擎同边级 F1；数字分表"],
              ["C7", "默认仅 L1 硬边；禁止全局时间+用户拼边"],
              ["C8", "关联键保留用于构图；可对 LLM prompt 降维"],
              ["C9", "硬门禁不含「LLM 必须剪对神 Case」"],
              ["C10", "F1 隙归因可测，禁空锅"],
              ["C11", "摄入窗≥60min；良性攻击前≥30min、攻击后≥15min"],
              ["C12", "soft 边仅 DETACH_TRIGGER 规则产生，必须标记 edge_type 并统计占比"],
              ["C13", "P3 必须机制级 OOD（非仅换传输工具同义词）"],
          ])

    h(doc, "3. 证据三角", 1)
    table(doc,
          ["证据", "角色", "主表"],
          [
              ["合成 20 战役", "主结果/消融/链首谱系", "冻结"],
              ["DARPA 切片", "syscall 层次负对照", "冻结"],
              ["Mini-Range", "同层真采+长窗咽喉应力+机制OOD", "新建"],
          ])

    # ---- steps ----
    h(doc, "4. Step 0 — 冻结与论文锚点（0.5h）", 1)
    bullet(doc, "锁定合成 CSV/脚本；预留 §5.x 与附录 Correlation/Ingestion Spec。")
    bullet(doc, "README_SCOPE.txt：范围/非目标/禁止宣称。")
    p(doc, "防御：「n=3」= 工程探针，非功效分析。")

    h(doc, "5. Step 1 — compose 靶场 + 统一采集（0.5–1d）", 1)
    p(doc, "[ws] --ssh--> [bastion] --ssh--> [appgw] --psql--> [db]；共享 hub=appgw/db；db 不对 ws 直连。")
    p(doc, "单机 docker-compose 共享宿主机时钟。建议 Fluent Bit/Vector：auth/pgaudit/session → 统一 JSON + host_ts_utc。")
    table(doc, ["服务", "必备"],
          [["bastion/appgw", "OpenSSH；Session ID/PID/转发映射可采"],
           ["db", "Postgres+pgaudit；cust_seg + ops_report；backend_pid↔客户端"],
           ["web（P3用）", "简易 nginx/httpd；文档根可写 assets 目录"],
           ["账号", "ext_contractor / dev_int / ops_backup / app_pool"]])
    p(doc, "验收：三跳日志可找回且有关联线索；集中 JSON 可按长窗切片。")

    h(doc, "6. Step 2 — Ingestion & Correlation Spec（0.5d）", 1)
    h(doc, "6.1 时间窗（修订：长窗）", 2)
    table(doc, ["窗", "定义", "默认"],
          [["摄入窗 W_ingest", "从集中日志拉取的墙钟范围", "≥60min（推荐 60–90min；可至 120min）"],
           ["背景前缀", "攻击开始前良性已跑", "≥30min"],
           ["攻击本体", "红队 6 跳剧本", "数分钟级可标注"],
           ["背景后缀", "攻击结束后良性仍跑", "≥15min"],
           ["硬边关联", "L1 会话/端口/pid 对齐", "不靠长窗本身"],
           ["软边 Δt", "仅 DETACH_TRIGGER 后备用", "预声明（如 ≤10min），写入 config"]])
    p(doc, "禁止再使用「整战役仅 T±2min」作为唯一摄入窗。±2min 只可作 checklist 对齐容差，不作图规模来源。", bold=True)

    h(doc, "6.2 事件类（类内全量）", 2)
    table(doc, ["Class", "→ action"],
          [["SSH_ACCEPT", "ssh_login"],
           ["SSH_CHANNEL", "proxy_connect"],
           ["SQL_STMT", "db_query"],
           ["FILE_PERM", "permission_change"],
           ["FILE_ARCH", "file_archive"],
           ["FILE_XFER / STAGE_PUBLIC", "file_transfer 或 stage_to_public_web"],
           ["DETACH_TRIGGER", "job_schedule / process_detach（预声明）"]])
    p(doc, "类外丢弃并计数。")

    h(doc, "6.3 双层字段 L0/L1/L2", 2)
    table(doc, ["层", "内容", "用途"],
          [["L0", "原始 JSON/raw", "复核"],
           ["L1 corr_*", "session/pid/端口/backend_pid/五元组可对齐子集", "硬连边"],
           ["L2 LLM 视图", "time,user,action,command,src,dst", "与主实验对齐"],
           ["可丢", "无关联作用的装饰字段", "附录 Gap"]])

    h(doc, "6.4 连边规则（修订：L1 + 受限 soft）", 2)
    bullet(doc, "Hard：SSH session/PID 树/ProxyJump；appgw 转发↔PG 客户端；同 session 命令序。")
    bullet(doc, "Soft（唯一例外）：存在 DETACH_TRIGGER 时，trigger→后续同 user+同 host、Δt 内作业；edge_type=soft，附 trigger_eid。")
    bullet(doc, "禁止：无 trigger 的纯时间+用户全图兜底。")
    bullet(doc, "时间窗只裁剪候选，不作唯一连边依据。")
    p(doc, "论文句：底层在脱离点存在因果断层；受限 soft 边显式进入候选，由 LLM 做语义裁决；默认硬边保证不在 hub 上假全连接。")

    h(doc, "7. Step 3 — Hub 碰撞与长周期良性（0.5–1d）", 1)
    bullet(doc, "ops_backup 经同一 appgw 打同一 db：攻击前≥30min 周期 SELECT ops_report，攻击中持续，攻击后≥15min。")
    bullet(doc, "P2：近邻路径 tar 混淆（/var/log/app/ vs /var/log/app/../secret/），与攻击重叠。")
    bullet(doc, "门禁：hub 度数≥线性对照 3×；link_fail_rate 披露；禁止降阈值凑数。")
    bullet(doc, "软观测：闭包 FP 相对单路径方向；不显著则加强噪声/下毒或写局限。")

    h(doc, "8. Step 4 — 三条剧本（1d）", 1)
    table(doc, ["跳", "action", "动作"],
          [["v1", "ssh_login", "→bastion"],
           ["v2", "proxy_connect", "→appgw"],
           ["v3", "db_query", "cust_seg"],
           ["v4", "permission_change", "chmod"],
           ["v5", "file_archive", "tar"],
           ["v6", "外传", "见分化"]])
    table(doc, ["ID", "要点"],
          [["P1", "外包外传；可用 scp/curl；长窗碰撞"],
           ["P2", "近邻 tar 下毒；不设神 Case 分数门禁"],
           ["P3", "机制级 OOD：tar 后 mv/cp 至 /var/www/html/assets/（或等价公开目录）；无显式出站工具；可选外部 curl 拉取仅作验证不进攻击边 GT（GT 可标 stage 边）"]])
    p(doc, "执行：先开长周期良性 → 记 T_attack_start → playbook → T_attack_end → 良性再跑≥15min → 按 W_ingest 打包整段 raw。")
    p(doc, "P1/P2 默认不引入 crontab 脱离；若加脱离演示，必须产生 DETACH_TRIGGER 日志并走 soft 边规则。")

    h(doc, "9. Step 5 — 映射实现（1d）", 1)
    bullet(doc, "ingest → events（含 corr，无 GT 过滤）→ annotate_gt → build_graph(hard[+soft]) → check_hub/check_link → 独立 cache。")
    bullet(doc, "反作弊：无 GT 仍 ingested；删 checklist 只改标签不删事件；无 corr 不得跨会话交叉边。")
    table(doc, ["指标", "含义"],
          [["lines_* / dropped_by_class", "摄入漏斗"],
           ["link_* / link_fail_rate", "硬关联质量"],
           ["n_soft_edges / soft_ratio", "受限软边占比"],
           ["coverage_gap_nodes", "无边孤立攻击相关节点"],
           ["hub_degree / background_minutes", "长窗咽喉"],
           ["manual_edge_fixes", "必须为 0"]])

    h(doc, "10. Step 6 — 评测（0.5–1d）", 1)
    bullet(doc, "GT 链首主报；Captain-SinglePath + 闭包 FP；results_pilot.csv。")
    bullet(doc, "硬门禁：长窗与 hub、确定性、关联质量、P3 不崩、manual_edge_fixes=0。")
    bullet(doc, "软目标：降 FP/抬 F1 方向对；允许低于合成；失败诚实写。")
    bullet(doc, "报表增加：|V|,|E|（应显著大于旧 4min 切片）、background_minutes、soft_ratio、P3 分行。")

    h(doc, "11. Step 7 — 论文写入（0.5d）", 1)
    bullet(doc, "§5.x：长窗背景、硬/软边分工、hub、机制 OOD、可证归因、局限。")
    bullet(doc, "F1 隙：归因到摄入/关联/分布偏移（有表）；工时/候选集收缩托底；对齐降 FP，不主吹「只要召回」。")
    bullet(doc, "摘要半句：Mini-Range（n=3，≥1h 背景噪声窗、会话硬因果、机制级外传变体）验证可迁移性；主结论仍锚定合成。")
    bullet(doc, "答「真实环境没用？」：Pilot 是应力测试暴露工程缝；主方法与迁移路径分宣称。")
    bullet(doc, "答「硬边是否漏 LotL？」：默认硬边防假全连接；脱离点用受限 soft+LLM 裁决；无 trigger 计 coverage_gap。")

    h(doc, "12. Step 8 — 审稿预演", 1)
    table(doc, ["质问", "应答"],
          [["4 分钟玩具图？", "已改≥60min 摄入+前后背景；报表给 |V|/|E|"],
           ["硬边漏脱离？", "受限 soft；无 trigger 不瞎缝；记 FN/gap"],
           ["soft 是否又假全连接？", "仅 trigger 门控；统计 soft_ratio；禁全局时间用户兜底"],
           ["P3 同义词？", "Web 暂存机制级，无显式出站工具"],
           ["映射作弊？", "全量+双阶段+无GT仍在"],
           ["LLM 补因果？", "边规则固定；LLM 只评分剪枝"],
           ["改主数据？", "冻结；pilot 外挂"]])

    h(doc, "13. 目录交付物", 1)
    table(doc, ["路径", "内容"],
          [["README_SCOPE.txt", "范围/非目标/禁止"],
           ["INGESTION_SPEC.md", "长窗+L0/L1/L2+hard/soft 规则"],
           ["docker-compose + 采集配置", "含 web 组件"],
           ["benign_generator（长周期）", "前30+中+后15"],
           ["playbooks p1/p2/p3", "P3=stage to webroot"],
           ["raw/ / checklist / scripts / results_pilot.csv", "独立 cache"]])

    h(doc, "14. 日程与小白+AI 工期", 1)
    table(doc, ["日", "产出"],
          [["D0", "冻结+范围"],
           ["D1", "compose+采集+SPEC（含 soft 规则）"],
           ["D2", "长周期良性+三剧本 raw/GT"],
           ["D3", "构图门禁+评测 CSV"],
           ["D4", "§5.x+附录+预演"]])
    p(doc, "小白+AI 现实总工期约 6–10 个工作日；最长耗在长窗采集排障与 L1 关联，不在 API。")

    h(doc, "15. 最终形态", 1)
    p(doc, "冻结主表 → 单机真采+统一时间戳 → ≥1h 长窗背景噪声 → L1 硬边优先 + DETACH_TRIGGER 受限 soft 边 → "
      "共享咽喉并发与 P2 近邻下毒 → P3 Web 暂存机制级 OOD → 独立评测与可证归因；"
      "crontab 脱离：有 trigger 才软缝，无 trigger 记 coverage_gap，禁止全局时间用户拼边。", bold=True)

    doc.save(OUT)
    print("WROTE", OUT)


if __name__ == "__main__":
    build()
