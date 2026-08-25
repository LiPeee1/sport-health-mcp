from __future__ import annotations

from copy import deepcopy
from typing import Any

REPORT_FORMAT_VERSION = "1.0"

_REPORT_CONTRACT: dict[str, Any] = {
    "format_version": REPORT_FORMAT_VERSION,
    "title": "运动复盘",
    "default_language": "zh-CN",
    "audience": "大众运动者",
    "purpose": "提供运动分析师式复盘，不重复设备应用已经展示的运动摘要",
    "section_order": [
        "核心判断",
        "表现分析",
        "身体反应",
        "训练建议",
    ],
    "section_rules": {
        "核心判断": {
            "required": True,
            "content": "用一段话说明本次训练最重要的判断及其主要原因",
            "max_paragraphs": 1,
        },
        "表现分析": {
            "required": True,
            "content": "只解释设备摘要无法直接揭示的阶段、节奏或执行特征",
            "max_paragraphs": 3,
        },
        "身体反应": {
            "required": False,
            "content": "仅在心率、恢复或环境对训练解释有实质影响时出现",
            "max_paragraphs": 3,
        },
        "训练建议": {
            "required": True,
            "content": "给出2至4条可执行建议，每条同时说明数据理由",
            "max_items": 4,
        },
    },
    "writing_rules": [
        "采用运动分析师口吻，直接、克制、自然",
        "不逐项复述距离、时长、热量、平均值等设备摘要",
        "正文最多保留6个对判断或建议必要的数字",
        "先给判断，再给支持判断的必要证据",
        "每条建议必须包含行动、理由和适用条件",
        "不使用总分、星级或缺乏个人基线的好坏评级",
        "训练目标未知时只评价执行特征，不判断是否完成计划",
        "没有个人最大心率或阈值心率时，不输出个体化心率区间",
        "不把单日HRV、静息心率或睡眠变化写成确定结论",
        "不使用固定180步频评价所有跑者",
        "不在正文介绍工具、模型、提示词或报告生成过程",
        "仅在存在明确风险触发条件时给出健康警示",
    ],
    "omit_by_default": [
        "设备应用已展示的完整指标表",
        "没有改变结论的原始环境字段",
        "算法名称和计算过程",
        "置信度标签的反复展示",
        "宽泛的补水、拉伸、早睡等固定建议",
        "冗长免责声明",
    ],
    "closing_note": "用于运动训练复盘，不用于疾病诊断或治疗。",
}


def get_report_contract() -> dict[str, Any]:
    """Return an isolated copy of the stable report-writing contract."""
    return deepcopy(_REPORT_CONTRACT)
