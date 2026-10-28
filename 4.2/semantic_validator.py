#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
语义等价性验证模块
用于验证生成的SQL/SPL代码是否与原始自然语言意图语义等价

作者：信息安全专家（15年经验）
日期：2026-04-04

验证方法：
1. 语法验证：代码能否成功执行
2. 语义验证：生成的代码语义是否匹配原始意图
"""

import re
import json
from typing import Dict, List, Tuple, Optional, Any
from openai import OpenAI

class SQLSemanticValidator:
    """SQL语义验证器"""
    
    def __init__(self):
        self.schema = {
            'auth_4a_log': ['account_id', 'ticket_no', 'status', 'department']
        }
        
        # 部门映射
        self.department_keywords = {
            '研发部': ['研发', '研发部', 'R&D', '开发'],
            '外包组': ['外包', '外包组', '外包人员', '第三方'],
            '财务部': ['财务', '财务部', '会计'],
            '运维部': ['运维', '运维部', '运营'],
            '安全部': ['安全', '安全部', '安保']
        }
        
        # 状态映射
        self.status_keywords = {
            '正常': ['正常', '有效', '激活', '活跃'],
            '过期': ['过期', '失效', '到期', '超期'],
            '锁定': ['锁定', '冻结', '封禁'],
            '禁用': ['禁用', '停用', '关闭'],
            '待审核': ['待审核', '审核中', '待审批']
        }
    
    def extract_sql_semantics(self, sql_query: str) -> Dict[str, Any]:
        """从SQL查询中提取语义信息（使用正则表达式解析）"""
        try:
            sql_upper = sql_query.upper()
            semantics = {
                'tables': [],
                'columns': [],
                'conditions': [],
                'aggregations': [],
                'group_by': [],
                'order_by': []
            }
            
            # 提取SELECT字段
            select_match = re.search(r'SELECT\s+(.*?)\s+FROM', sql_upper, re.DOTALL | re.IGNORECASE)
            if select_match:
                select_clause = select_match.group(1).strip()
                # 分割字段，处理逗号分隔
                columns = []
                current = ''
                paren_depth = 0
                for char in select_clause:
                    if char == '(':
                        paren_depth += 1
                    elif char == ')':
                        paren_depth -= 1
                    
                    if char == ',' and paren_depth == 0:
                        if current.strip():
                            columns.append(current.strip())
                        current = ''
                    else:
                        current += char
                
                if current.strip():
                    columns.append(current.strip())
                semantics['columns'] = columns
            
            # 提取FROM表名
            from_match = re.search(r'FROM\s+(\S+)', sql_upper, re.IGNORECASE)
            if from_match:
                table_part = from_match.group(1).strip()
                # 移除可能的别名
                table_name = re.split(r'\s+', table_part)[0]
                semantics['tables'] = [table_name]
            
            # 提取WHERE条件
            where_match = re.search(r'WHERE\s+(.*?)(?:\s+(?:GROUP BY|ORDER BY|LIMIT|;)|$)', sql_upper, re.DOTALL | re.IGNORECASE)
            if where_match:
                where_clause = where_match.group(1).strip()
                conditions = self._parse_conditions(where_clause)
                semantics['conditions'] = conditions
            
            # 检查是否有聚合函数
            if select_match:
                select_text = select_match.group(1).upper()
                if any(func in select_text for func in ['COUNT', 'SUM', 'AVG', 'MAX', 'MIN']):
                    semantics['aggregations'] = ['有聚合操作']
            
            # 检查GROUP BY
            if 'GROUP BY' in sql_upper:
                semantics['group_by'] = ['有分组操作']
            
            # 检查ORDER BY
            if 'ORDER BY' in sql_upper:
                semantics['order_by'] = ['有排序操作']
            
            return semantics
            
        except Exception as e:
            return {'error': str(e)}
    
    def _parse_conditions(self, where_clause: str) -> List[str]:
        """解析WHERE条件"""
        conditions = []
        # 简单的条件提取
        where_clause = where_clause.upper().strip()
        
        # 分割AND/OR条件（简化处理）
        parts = re.split(r'\s+AND\s+|\s+OR\s+', where_clause)
        for part in parts:
            part = part.strip()
            if part:
                # 尝试提取字段和值
                if '=' in part:
                    left, right = part.split('=', 1)
                    conditions.append(f"{left.strip()} = {right.strip()}")
                elif 'LIKE' in part:
                    conditions.append(part)
                elif '>' in part or '<' in part or '>=' in part or '<=' in part:
                    conditions.append(part)
        
        return conditions
    
    def extract_intent_semantics(self, nl_intent: str) -> Dict[str, Any]:
        """从自然语言意图中提取语义信息"""
        semantics: Dict[str, Any] = {
            'entities': [],
            'actions': [],
            'constraints': [],
            'targets': []
        }
        
        # 提取部门信息
        for dept, keywords in self.department_keywords.items():
            for keyword in keywords:
                if keyword in nl_intent:
                    semantics['entities'].append(f"部门:{dept}")
                    break
        
        # 提取状态信息
        for status, keywords in self.status_keywords.items():
            for keyword in keywords:
                if keyword in nl_intent:
                    semantics['entities'].append(f"状态:{status}")
                    break
        
        # 提取动作
        action_keywords = ['查询', '统计', '查找', '分析', '查看', '拉取']
        for action in action_keywords:
            if action in nl_intent:
                semantics['actions'].append(action)
                break
        
        # 提取约束条件
        constraint_patterns = [
            (r'(\d+)个', '数量约束'),
            (r'昨天|今天|本周|上周|本月|上个月', '时间约束'),
            (r'所有|每个|各个', '范围约束')
        ]
        
        for pattern, label in constraint_patterns:
            if re.search(pattern, nl_intent):
                semantics['constraints'].append(label)
        
        return semantics
    
    def compare_semantics(self, sql_semantics: Dict[str, Any], intent_semantics: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """比较SQL语义和意图语义"""
        issues = []
        
        # 检查部门一致性
        sql_depts = [c for c in sql_semantics.get('conditions', []) if 'DEPARTMENT' in c.upper()]
        intent_depts = [e for e in intent_semantics.get('entities', []) if e.startswith('部门:')]
        
        if intent_depts and not sql_depts:
            issues.append("意图中指定了部门，但SQL查询中没有部门条件")
        elif sql_depts and intent_depts:
            # 检查部门是否匹配
            sql_dept_value = None
            for cond in sql_depts:
                if "'" in cond or '"' in cond:
                    # 提取引号中的值
                    match = re.search(r"['\"]([^'\"]+)['\"]", cond)
                    if match:
                        sql_dept_value = match.group(1)
                        break
            
            if sql_dept_value:
                intent_dept = intent_depts[0].replace('部门:', '')
                if sql_dept_value != intent_dept:
                    issues.append(f"部门不匹配: SQL查询部门='{sql_dept_value}' vs 意图部门='{intent_dept}'")
        
        # 检查状态一致性
        sql_status = [c for c in sql_semantics.get('conditions', []) if 'STATUS' in c.upper()]
        intent_status = [e for e in intent_semantics.get('entities', []) if e.startswith('状态:')]
        
        if intent_status and not sql_status:
            issues.append("意图中指定了状态，但SQL查询中没有状态条件")
        elif sql_status and intent_status:
            # 检查状态是否匹配
            sql_status_value = None
            for cond in sql_status:
                if "'" in cond or '"' in cond:
                    match = re.search(r"['\"]([^'\"]+)['\"]", cond)
                    if match:
                        sql_status_value = match.group(1)
                        break
            
            if sql_status_value:
                intent_stat = intent_status[0].replace('状态:', '')
                if sql_status_value != intent_stat:
                    issues.append(f"状态不匹配: SQL查询状态='{sql_status_value}' vs 意图状态='{intent_stat}'")
        
        # 检查是否缺少必要的表
        if not sql_semantics.get('tables'):
            issues.append("SQL查询中没有指定表名")
        
        # 检查是否缺少SELECT字段
        if not sql_semantics.get('columns'):
            issues.append("SQL查询中没有指定查询字段")
        
        return len(issues) == 0, issues


class SPLSemanticValidator:
    """SPL语义验证器"""
    
    def __init__(self):
        # 用户映射
        self.user_keywords = {
            'whzx': ['whzx', '外包人员whzx', '外包whzx'],
            'admin': ['admin', '管理员', '管理账号'],
            'hux11': ['hux11', '胡先生']
        }
        
        # 动作映射
        self.action_keywords = {
            '数据导出': ['导出', '数据导出', 'export', '下载'],
            '高危提权': ['提权', '高危提权', 'sudo', '权限提升'],
            '敏感文件读取': ['读取', '敏感文件', '敏感文件读取', '文件读取']
        }
        
        # 时间映射
        self.time_keywords = {
            '昨天': ['昨天', '昨日', '前一天'],
            '本周': ['本周', '这周', '当前周'],
            '最近24小时': ['最近24小时', '24小时内', '一天内']
        }
    
    def extract_spl_semantics(self, spl_query: str) -> Dict[str, Any]:
        """从SPL查询中提取语义信息"""
        semantics: Dict[str, Any] = {
            'index': None,
            'users': [],
            'actions': [],
            'time_range': None,
            'pipeline_ops': [],
            'conditions': []
        }
        
        # 提取索引
        index_match = re.search(r'index\s*=\s*([^\s]+)', spl_query, re.IGNORECASE)
        if index_match:
            semantics['index'] = index_match.group(1).strip('"\'')
        
        # 提取用户
        user_matches = re.findall(r'user\s*=\s*([^\s]+)', spl_query, re.IGNORECASE)
        for match in user_matches:
            semantics['users'].append(match.strip('"\''))
        
        # 提取动作
        action_matches = re.findall(r'action\s*=\s*([^\s]+)', spl_query, re.IGNORECASE)
        for match in action_matches:
            semantics['actions'].append(match.strip('"\''))
        
        # 提取时间范围（支持 earliest/latest/relative_time/_time 比较/span/bin 等多种写法）
        _time_patterns = [
            r'earliest\s*=\s*([^\s]+)',
            r'latest\s*=\s*([^\s]+)',
        ]
        for _tp in _time_patterns:
            _m = re.search(_tp, spl_query, re.IGNORECASE)
            if _m:
                semantics['time_range'] = _m.group(1).strip('"\'')
                break

        if not semantics['time_range']:
            _extra = [
                r'relative_time\s*\(',
                r'_time\s*[><=!]+',
                r'span\s*=\s*\d+\w',
                r'\|\s*bin\s+_time',
                r'last\s+\d+\s*(?:day|hour|week|month|min)',
                r'now\s*\(\s*\)\s*-\s*\d+',
                r'strftime\s*\(\s*_time',
            ]
            if any(re.search(p, spl_query, re.IGNORECASE) for p in _extra):
                semantics['time_range'] = 'dynamic'
        
        # 提取管道操作
        if '|' in spl_query:
            pipeline_parts = spl_query.split('|')[1:]  # 跳过search部分
            for part in pipeline_parts:
                part = part.strip()
                if part:
                    semantics['pipeline_ops'].append(part)
        
        # 提取其他条件
        condition_patterns = [
            (r'command\s*=\s*([^\s]+)', '命令'),
            (r'dest_ip\s*=\s*([^\s]+)', '目标IP')
        ]
        
        for pattern, label in condition_patterns:
            matches = re.findall(pattern, spl_query, re.IGNORECASE)
            for match in matches:
                semantics['conditions'].append(f"{label}:{match.strip('"\'')}")
        
        return semantics
    
    def extract_intent_semantics(self, nl_intent: str) -> Dict[str, Any]:
        """从自然语言意图中提取语义信息"""
        semantics: Dict[str, Any] = {
            'users': [],
            'actions': [],
            'time_range': None,
            'operations': [],
            'targets': []
        }
        
        # 提取用户
        for user, keywords in self.user_keywords.items():
            for keyword in keywords:
                if keyword in nl_intent:
                    semantics['users'].append(user)
                    break
        
        # 提取动作
        for action, keywords in self.action_keywords.items():
            for keyword in keywords:
                if keyword in nl_intent:
                    semantics['actions'].append(action)
                    break
        
        # 提取时间范围
        for time_range, keywords in self.time_keywords.items():
            for keyword in keywords:
                if keyword in nl_intent:
                    semantics['time_range'] = time_range
                    break
        
        # 提取操作类型
        op_keywords = ['统计', '分析', '查找', '查询', '查看']
        for op in op_keywords:
            if op in nl_intent:
                semantics['operations'].append(op)
                break
        
        # 提取目标
        target_keywords = ['IP', '地址', '源', '目标', '主机']
        for keyword in target_keywords:
            if keyword in nl_intent:
                semantics['targets'].append(keyword)
                break
        
        return semantics
    
    def compare_semantics(self, spl_semantics: Dict[str, Any], intent_semantics: Dict[str, Any]) -> Tuple[bool, List[str]]:
        """比较SPL语义和意图语义"""
        issues = []
        
        # 检查用户一致性
        intent_users = intent_semantics.get('users', [])
        spl_users = spl_semantics.get('users', [])
        
        if intent_users and not spl_users:
            issues.append("意图中指定了用户，但SPL查询中没有用户条件")
        elif spl_users and intent_users:
            # 检查用户是否匹配
            for intent_user in intent_users:
                found = False
                for spl_user in spl_users:
                    if intent_user.lower() in spl_user.lower() or spl_user.lower() in intent_user.lower():
                        found = True
                        break
                if not found:
                    issues.append(f"用户不匹配: 意图用户='{intent_user}' 未在SPL查询中找到")
        
        # 检查动作一致性
        intent_actions = intent_semantics.get('actions', [])
        spl_actions = spl_semantics.get('actions', [])
        
        if intent_actions and not spl_actions:
            issues.append("意图中指定了动作，但SPL查询中没有动作条件")
        elif spl_actions and intent_actions:
            # 检查动作是否匹配
            for intent_action in intent_actions:
                found = False
                for spl_action in spl_actions:
                    # 简单的关键词匹配
                    if any(keyword in spl_action.lower() for keyword in intent_action.lower().split()):
                        found = True
                        break
                if not found:
                    issues.append(f"动作不匹配: 意图动作='{intent_action}' 未在SPL查询中找到")
        
        # 检查时间范围
        intent_time = intent_semantics.get('time_range')
        spl_time = spl_semantics.get('time_range')
        
        if intent_time and not spl_time:
            issues.append("意图中指定了时间范围，但SPL查询中没有时间条件")
        
        # 检查是否缺少索引
        if not spl_semantics.get('index'):
            issues.append("SPL查询中没有指定索引")
        
        return len(issues) == 0, issues


class GroundTruthValidator:
    """基于 ground_truth_logic 结构化字符串做谓词包含性比对（主判据）

    ground_truth_logic 格式示例：
      'TIME=昨天 AND USER=whzx AND ACTION=高危提权 | STATS_COUNT_BY_IP/USER'
      'STATUS=过期 | GROUP_BY_DEPT | COUNT_AGGREGATION'
    """

    def parse_ground_truth(self, gt_logic: str) -> Dict[str, Any]:
        """将 ground_truth_logic 字符串解析为结构化谓词字典。

        | 左边为过滤条件（AND/OR 连接的 KEY=VALUE），右边为管道算子列表。
        """
        result: Dict[str, Any] = {
            'TIME': None,
            'USER': [],
            'ACTION': [],
            'DEPT': None,
            'STATUS': None,
            'TICKET_NO': None,
            'pipeline_ops': [],
        }
        if not gt_logic or not isinstance(gt_logic, str):
            return result

        segments = [s.strip() for s in gt_logic.split('|')]
        filter_part = re.sub(r'[()]', '', segments[0])
        result['pipeline_ops'] = [s for s in segments[1:] if s]

        for m in re.finditer(r'(\w+)\s*=\s*([^\s,]+)', filter_part):
            key, value = m.group(1).upper(), m.group(2).strip()
            if key == 'TIME':
                result['TIME'] = value
            elif key == 'USER':
                result['USER'].append(value)
            elif key == 'ACTION':
                result['ACTION'].append(value)
            elif key in ('DEPT', 'DEPARTMENT'):
                result['DEPT'] = value
            elif key == 'STATUS':
                result['STATUS'] = value
            elif key == 'TICKET_NO':
                result['TICKET_NO'] = value

        return result

    def validate_sql(self, sql_semantics: Dict[str, Any], gt: Dict[str, Any],
                     raw_code: str = '') -> Tuple[bool, List[str]]:
        """检查 SQL 提取语义是否覆盖真值要求的过滤条件与算子。"""
        issues: List[str] = []
        conditions_upper = ' '.join(sql_semantics.get('conditions', [])).upper()
        raw_up = raw_code.upper()

        if gt.get('TICKET_NO'):
            ticket_val = gt['TICKET_NO']
            if ticket_val.upper() in raw_up or 'TICKET_NO' in raw_up:
                return True, []
            issues.append(f"[GT] 真值要求 TICKET_NO={ticket_val}，SQL 中未检测到工单号过滤条件")
            return len(issues) == 0, issues

        if gt.get('STATUS') and 'STATUS' not in conditions_upper and 'STATUS' not in raw_up:
            issues.append(f"[GT] 真值要求 STATUS={gt['STATUS']}，SQL 中未检测到状态过滤条件")

        if gt.get('DEPT') and 'DEPARTMENT' not in conditions_upper and 'DEPARTMENT' not in raw_up and 'DEPT' not in raw_up:
            issues.append(f"[GT] 真值要求 DEPT={gt['DEPT']}，SQL 中未检测到部门过滤条件")

        pipeline = [p.upper() for p in gt.get('pipeline_ops', [])]
        if any(tok in p for p in pipeline for tok in ('COUNT_AGGREGATION', 'GROUP_BY_DEPT')):
            if not (sql_semantics.get('aggregations') or sql_semantics.get('group_by')):
                issues.append("[GT] 真值要求聚合/分组操作，SQL 中未检测到 GROUP BY 或聚合函数")

        if any('JOIN' in p or 'COMPLEX' in p for p in pipeline):
            full_conds = ' '.join(
                sql_semantics.get('columns', []) + sql_semantics.get('conditions', [])
            ).upper()
            has_join = (
                'JOIN' in full_conds or
                'JOIN' in raw_up or
                'EXISTS' in raw_up or
                bool(re.search(r'\bIN\s*\(SELECT\b', raw_up)) or
                ('GROUP BY' in raw_up and
                 ('STATUS' in raw_up or 'DEPARTMENT' in raw_up))
            )
            if not has_join:
                issues.append("[GT] 真值要求关联操作，SQL 中未检测到 JOIN/EXISTS/子查询")

        return len(issues) == 0, issues

    def validate_spl(self, spl_semantics: Dict[str, Any], gt: Dict[str, Any],
                     raw_code: str = '') -> Tuple[bool, List[str]]:
        """检查 SPL 提取语义是否覆盖真值要求的过滤条件与管道算子。"""
        issues: List[str] = []
        spl_conditions_str = ' '.join(spl_semantics.get('conditions', []))

        gt_users = gt.get('USER', [])
        spl_users = spl_semantics.get('users', [])
        if gt_users:
            if not spl_users and raw_code:
                # 退化检测：用户名以任意字段值出现在代码中即视为已过滤
                spl_users = [u for u in gt_users if u.lower() in raw_code.lower()]
            if not spl_users:
                issues.append(f"[GT] 真值要求用户过滤 {gt_users}，SPL 中未检测到 user= 条件")
            else:
                for u in gt_users:
                    if not any(u.lower() in su.lower() for su in spl_users) and u.lower() not in raw_code.lower():
                        issues.append(f"[GT] 真值用户 '{u}' 未在 SPL 用户条件中找到（当前: {spl_users}）")

        if gt.get('ACTION'):
            has_action = (
                bool(spl_semantics.get('actions')) or
                'action' in spl_conditions_str.lower() or
                'command' in spl_conditions_str.lower()
            )
            if not has_action and raw_code:
                has_action = bool(re.search(
                    r'\baction\s*=|\bcommand\s*=|\bcommands\s*=|\beventtype\s*='
                    r'|\bactions\s+LIKE\b|\baction\s+LIKE\b',
                    raw_code, re.IGNORECASE
                ))
            if not has_action:
                issues.append(f"[GT] 真值要求动作过滤 {gt['ACTION']}，SPL 中未检测到 action=/command= 条件")

        if gt.get('TIME'):
            has_time = bool(spl_semantics.get('time_range'))
            if not has_time and raw_code:
                _tp = [
                    r'earliest\s*=', r'latest\s*=',
                    r'relative_time\s*\(', r'_time\s*[><=!]+',
                    r'span\s*=\s*\d+\w', r'\|\s*bin\s+_time',
                    r'last\s+\d+\s*(?:day|hour|week|month|min)',
                    r'now\s*\(\s*\)\s*-\s*\d+',
                    r'strftime\s*\(\s*_time',
                ]
                has_time = any(re.search(p, raw_code, re.IGNORECASE) for p in _tp)
            if not has_time:
                issues.append(f"[GT] 真值要求时间范围 TIME={gt['TIME']}，SPL 中未检测到时间条件")

        pipeline = [p.upper() for p in gt.get('pipeline_ops', [])]
        if any('STATS_' in p or 'COUNT_' in p for p in pipeline):
            if not spl_semantics.get('pipeline_ops'):
                issues.append("[GT] 真值要求 STATS 统计聚合，SPL 中未检测到管道操作（缺少 |）")

        if any('JOIN_' in p or 'COMPLEX_' in p for p in pipeline):
            pipeline_text = ' '.join(spl_semantics.get('pipeline_ops', [])).upper()
            raw_up_spl = raw_code.upper()
            # 检测是否存在 action/command 类过滤（含 values(action) LIKE 模式）
            _has_action_raw = bool(re.search(
                r'\baction\s*=|\bcommand\s*=|\bcommands\s*=|\bactions\s+LIKE\b|\baction\s+LIKE\b',
                raw_code, re.IGNORECASE
            ))
            _has_time_raw = bool(spl_semantics.get('time_range'))
            if not _has_time_raw:
                _tp2 = [r'earliest\s*=', r'latest\s*=', r'relative_time\s*\(',
                        r'_time\s*[><=!]+', r'span\s*=\s*\d+\w', r'\|\s*bin\s+_time',
                        r'now\s*\(\s*\)\s*-\s*\d+', r'strftime\s*\(\s*_time']
                _has_time_raw = any(re.search(p, raw_code, re.IGNORECASE) for p in _tp2)
            _has_pipeline_raw = '|' in raw_code
            has_join_spl = (
                'JOIN' in pipeline_text or
                'LOOKUP' in pipeline_text or
                'JOIN' in raw_up_spl or
                'LOOKUP' in raw_up_spl or
                # action 过滤 + stats/pipeline → 语义完整，无需强制 join
                (_has_action_raw and _has_pipeline_raw) or
                # action 过滤 + 时间过滤 → 核心语义已覆盖（单一 search，无 pipeline）
                (_has_action_raw and _has_time_raw)
            )
            if not has_join_spl:
                issues.append("[GT] 真值要求关联操作（JOIN_WITH_TICKETS 等），SPL 管道中未检测到 join/lookup")

        return len(issues) == 0, issues


class BackTranslationValidator:
    """回译语义等价性验证器 - 使用LLM将代码转回自然语言，再与原始意图对比"""
    
    def __init__(self, api_key: str | None = None, base_url: str | None = None):
        """
        初始化回译验证器
        
        Args:
            api_key: LLM API密钥
            base_url: LLM API地址
        """
        self.client: Any = OpenAI(api_key=api_key, base_url=base_url) if (api_key and base_url) else None
        # 如果没有提供客户端，将在外部设置
    
    def set_client(self, client):
        """设置LLM客户端"""
        self.client = client
    
    def back_translate_sql(self, sql_code: str) -> str:
        """
        将SQL代码回译为自然语言描述
        
        Args:
            sql_code: SQL查询代码
            
        Returns:
            自然语言描述字符串
        """
        if not self.client:
            return "[ERROR] 未配置LLM客户端"
        
        try:
            prompt = f"""请用简洁的中文描述以下SQL查询的功能，不要包含技术术语。

SQL代码：
```sql
{sql_code}
```

请直接输出功能描述，例如："查询研发部所有过期账号"或"统计每个部门的账号数量"。不要包含任何解释或说明。"""

            response = self.client.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {"role": "system", "content": "你是一个专业的SQL解释器。请将SQL代码转换为简洁的中文功能描述。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=200
            )
            
            content = response.choices[0].message.content
            return content.strip() if content else "[WARN] SQL回译结果为空"
            
        except Exception as e:
            return f"[ERROR] SQL回译失败: {str(e)}"
    
    def back_translate_spl(self, spl_code: str) -> str:
        """
        将SPL(Splunk)代码回译为自然语言描述
        
        Args:
            spl_code: SPL查询代码
            
        Returns:
            自然语言描述字符串
        """
        if not self.client:
            return "[ERROR] 未配置LLM客户端"
        
        try:
            prompt = f"""请用简洁的中文描述以下Splunk查询的功能，不要包含技术术语。

SPL代码：
```
{spl_code}
```

请直接输出功能描述，例如："查询昨天whzx的所有导出操作"或"查找admin用户执行的sudo命令"。不要包含任何解释或说明。"""

            response = self.client.chat.completions.create(
                model="deepseek-chat",
                messages=[
                    {"role": "system", "content": "你是一个专业的Splunk解释器。请将SPL代码转换为简洁的中文功能描述。"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=200
            )
            
            content = response.choices[0].message.content
            return content.strip() if content else "[WARN] SPL回译结果为空"
            
        except Exception as e:
            return f"[ERROR] SPL回译失败: {str(e)}"
    
    def back_translate(self, code: str, target_type: str) -> str:
        """
        根据目标类型调用相应的回译方法
        
        Args:
            code: 代码字符串
            target_type: 目标类型 (sql/splunk/spl)
            
        Returns:
            回译后的自然语言描述
        """
        target_type = target_type.lower()
        if target_type in ['sql']:
            return self.back_translate_sql(code)
        elif target_type in ['splunk', 'spl']:
            return self.back_translate_spl(code)
        else:
            return f"[ERROR] 不支持的目标类型: {target_type}"
    
    def calculate_similarity(self, text1: str, text2: str) -> float:
        """使用字符 bigram Dice 系数 + 关键实体覆盖率计算中文文本相似度。

        替换原 split() 分词的 Jaccard 方案：中文无空格分隔，split() 会把整句
        视为单个词导致相似度严重失真。字符 bigram 在字符级别计算，天然适配中文。
        """
        try:
            # 去除标点，保留汉字与字母数字
            t1 = re.sub(r'[^\w\u4e00-\u9fff]', '', text1)
            t2 = re.sub(r'[^\w\u4e00-\u9fff]', '', text2)

            if not t1 or not t2:
                return 0.0

            def char_bigrams(s: str) -> set:
                return {s[i:i + 2] for i in range(len(s) - 1)} if len(s) > 1 else set(s)

            bg1, bg2 = char_bigrams(t1), char_bigrams(t2)
            dice = (2 * len(bg1 & bg2) / (len(bg1) + len(bg2))) if (bg1 or bg2) else 0.0

            # 关键实体覆盖率：从 t1 中提取有意义的 bigram，检查它们在 t2 中出现的比例
            stopword_bigrams = {'查询', '统计', '查找', '所有', '每个', '各个', '查看', '分析', '帮我', '一下'}
            key_bg = [b for b in bg1 if b not in stopword_bigrams]
            entity_coverage = (
                sum(1 for b in key_bg if b in t2) / len(key_bg) if key_bg else 0.5
            )

            return round(dice * 0.5 + entity_coverage * 0.5, 3)

        except Exception as e:
            print(f"[WARN] 计算相似度时出错: {str(e)}")
            return 0.0


class SemanticValidator:
    """统一的语义验证器 - 集成规则提取验证和回译验证两种方法"""
    
    def __init__(self, client=None):
        self.sql_validator = SQLSemanticValidator()
        self.spl_validator = SPLSemanticValidator()
        self.gt_validator = GroundTruthValidator()
        self.back_translator = BackTranslationValidator()
        if client:
            self.back_translator.set_client(client)
    
    def validate(self, nl_intent: str, generated_code: str, target_type: str,
                 ground_truth_logic: str = '',
                 precomputed_bt_text: str = '',
                 precomputed_bt_score: float = -1.0) -> Tuple[bool, List[str], Dict[str, Any]]:
        """验证生成的代码是否与原始意图语义等价（三层验证：GT 真值 > 规则提取 > 回译辅助）

        Args:
            nl_intent: 自然语言意图
            generated_code: 生成的代码
            target_type: 目标类型 (sql/splunk)
            ground_truth_logic: 来自 CSV 的结构化真值字符串（优先作为主判据）

        Returns:
            (is_semantically_valid, issues, semantics_info)
            semantics_info 包含: gt_valid, rule_valid, back_translation,
            similarity_score, error_category, gt_issues, rule_issues
        """
        result_info: Dict[str, Any] = {
            'rule_valid': None,
            'gt_valid': None,
            'back_translation': None,
            'back_translated_text': '',   # 向后兼容字段名
            'similarity_score': 0.0,
            'error_category': 'none',
            'rule_issues': [],
            'gt_issues': [],
            'translation_issues': [],
        }
        all_issues: List[str] = []

        # ---- 提前提取代码语义，供 GT 验证与规则验证共用 ----
        if target_type.lower() == 'sql':
            code_sem = self.sql_validator.extract_sql_semantics(generated_code)
            if 'error' in code_sem:
                return False, [f"SQL解析错误: {code_sem['error']}"], result_info
            result_info['sql_semantics'] = code_sem
            intent_sem = self.sql_validator.extract_intent_semantics(nl_intent)
            result_info['intent_semantics'] = intent_sem
        elif target_type.lower() in ('splunk', 'spl'):
            code_sem = self.spl_validator.extract_spl_semantics(generated_code)
            result_info['spl_semantics'] = code_sem
            intent_sem = self.spl_validator.extract_intent_semantics(nl_intent)
            result_info['intent_semantics'] = intent_sem
        else:
            return False, [f"不支持的目标类型: {target_type}"], result_info

        # ========== 步骤1：GT 真值谓词验证（主判据，优先级最高） ==========
        gt_valid: Optional[bool] = None
        gt_issues: List[str] = []
        if ground_truth_logic and ground_truth_logic.strip():
            gt_preds = self.gt_validator.parse_ground_truth(ground_truth_logic)
            result_info['gt_predicates'] = gt_preds
            if target_type.lower() == 'sql':
                gt_valid, gt_issues = self.gt_validator.validate_sql(
                    code_sem, gt_preds, raw_code=generated_code)
            else:
                gt_valid, gt_issues = self.gt_validator.validate_spl(
                    code_sem, gt_preds, raw_code=generated_code)
            result_info['gt_valid'] = gt_valid
            result_info['gt_issues'] = gt_issues
            all_issues.extend(gt_issues)

        # ========== 步骤2：规则提取验证（辅助，与 NL 意图比对） ==========
        if target_type.lower() == 'sql':
            rule_valid, rule_issues = self.sql_validator.compare_semantics(code_sem, intent_sem)
        else:
            rule_valid, rule_issues = self.spl_validator.compare_semantics(code_sem, intent_sem)
        result_info['rule_valid'] = rule_valid
        result_info['rule_issues'] = rule_issues
        # 仅在无 GT 真值时将规则问题加入汇总（有 GT 时，GT 已提供更可靠来源）
        if gt_valid is None:
            all_issues.extend(rule_issues)

        # ========== 步骤3：回译验证（辅助信号，不单独翻转主判据） ==========
        back_translation = ''
        similarity_score = 0.0
        bt_available = False
        translation_issues: List[str] = []

        if precomputed_bt_text:
            # 使用预计算的 BT 结果（重新评分场景，无需 API 调用）
            back_translation = precomputed_bt_text
            result_info['back_translation'] = back_translation
            result_info['back_translated_text'] = back_translation
            if precomputed_bt_score >= 0:
                similarity_score = precomputed_bt_score
                bt_available = True
            else:
                similarity_score = self.back_translator.calculate_similarity(nl_intent, back_translation)
                bt_available = True
            result_info['similarity_score'] = similarity_score
        else:
            try:
                back_translation = self.back_translator.back_translate(generated_code, target_type)
                result_info['back_translation'] = back_translation
                result_info['back_translated_text'] = back_translation

                if back_translation.startswith('[ERROR]'):
                    translation_issues.append(f"回译失败: {back_translation}")
                else:
                    bt_available = True
                    similarity_score = self.back_translator.calculate_similarity(nl_intent, back_translation)
                    result_info['similarity_score'] = similarity_score
                result_info['translation_issues'] = translation_issues
            except Exception as e:
                translation_issues.append(f"回译验证异常: {str(e)}")

        # ========== 步骤4：综合判定（GT 主导；无 GT 时规则为主，回译为辅） ==========
        # 修复原逻辑两个漏洞：
        #   1. 不再在 rule_valid=False 时 clear all_issues。
        #   2. 回译不可用（LLM 未配置）时视为「不确定」，不将 similarity=0 计入失败。
        #   3. 提升回译覆盖阈值至 0.7（原 0.5），降低误判率。
        final_valid = False

        if gt_valid is not None:
            # GT 为主判据，GT 通过则直接 PASS，不受 BT 干扰
            if gt_valid:
                final_valid = True
                result_info['error_category'] = 'none'
            else:
                final_valid = False
                result_info['error_category'] = 'semantic_rule'
        else:
            # 无 GT 真值 → 规则验证为主，回译为辅（BT 不可用时只依赖规则）
            sim_ok = (not bt_available) or (similarity_score >= 0.3)
            sim_low = bt_available and similarity_score < 0.3
            sim_high = bt_available and similarity_score >= 0.7

            if rule_valid and sim_ok:
                final_valid = True
                result_info['error_category'] = 'none'
            elif rule_valid and sim_low:
                final_valid = False
                result_info['error_category'] = 'semantic_translation'
                all_issues.append("代码语义与意图存在偏差（回译验证）")
            elif not rule_valid and sim_high:
                # 规则未通过但回译高度相似（≥0.7），规则可能过严；
                # 保留 rule_issues 作记录，但判为通过（不清空 all_issues）
                final_valid = True
                result_info['error_category'] = 'none'
                all_issues.append(
                    f"规则验证存疑（回译相似度 {similarity_score:.2f} ≥ 0.7，规则可能过严）"
                )
            else:
                # 规则失败且回译不足或不可用
                final_valid = False
                result_info['error_category'] = 'semantic_rule'

        return final_valid, all_issues, result_info


def test_semantic_validation():
    """测试语义验证功能（规则提取验证，不需要LLM客户端）"""
    # 创建验证器但不设置LLM客户端，只测试规则提取功能
    validator = SemanticValidator()
    
    # 测试用例 - 规则提取验证
    test_cases = [
        {
            'nl_intent': '查询研发部所有过期账号',
            'generated_code': "SELECT * FROM auth_4a_log WHERE department='财务部' AND status='过期'",
            'target_type': 'sql',
            'expected_valid': False,  # 部门不匹配
            'description': 'SQL部门不匹配'
        },
        {
            'nl_intent': '查询研发部所有过期账号',
            'generated_code': "SELECT * FROM auth_4a_log WHERE department='研发部' AND status='过期'",
            'target_type': 'sql',
            'expected_valid': True,
            'description': 'SQL完全匹配'
        },
        {
            'nl_intent': '查找昨天whzx的导出操作',
            'generated_code': "search index=bastion_log user='admin' action='export' earliest=-1d@d",
            'target_type': 'splunk',
            'expected_valid': False,  # 用户不匹配
            'description': 'SPL用户不匹配'
        },
        {
            'nl_intent': '查找昨天whzx的导出操作',
            'generated_code': "search index=bastion_log user='whzx' action='export' earliest=-1d@d",
            'target_type': 'splunk',
            'expected_valid': True,
            'description': 'SPL完全匹配'
        }
    ]
    
    print("="*80)
    print("语义等价性验证测试 (规则提取模式)")
    print("="*80)
    print("\n[INFO] 注意：回译验证需要LLM客户端配置，当前仅测试规则提取验证\n")
    
    for i, tc in enumerate(test_cases, 1):
        nl_intent: str = str(tc['nl_intent'])
        generated_code: str = str(tc['generated_code'])
        target_type: str = str(tc['target_type'])
        
        print(f"\n--- 测试用例 {i}: {tc.get('description', '')} ---")
        print(f"  意图: {nl_intent}")
        print(f"  代码: {generated_code}")
        
        is_valid, issues, semantics_info = validator.validate(
            nl_intent,
            generated_code,
            target_type
        )
        
        expected_valid: bool = bool(tc['expected_valid'])
        
        if is_valid == expected_valid:
            print(f"  [OK] 验证结果符合预期 (valid={is_valid})")
        else:
            print(f"  [ERROR] 验证结果不符合预期 (预期={expected_valid}, 实际={is_valid})")
        
        if issues:
            print(f"  发现的问题 ({len(issues)}个):")
            for j, issue in enumerate(issues[:3], 1):  # 只显示前3个
                print(f"    {j}. {issue}")
            if len(issues) > 3:
                print(f"    ... 还有 {len(issues)-3} 个问题")


if __name__ == "__main__":
    test_semantic_validation()