# -*- coding: utf-8 -*-
"""
输出格式化模块
生成清晰美观的清单格式
"""

from datetime import datetime
from typing import List, Dict


class Formatter:
    """消息格式化器"""

    # 类型对应的图标
    TYPE_ICONS = {
        "会议": "📅",
        "报送": "📝",
        "提醒": "🔔",
        "通知": "📢"
    }

    # 紧急程度对应的颜色标记
    URGENCY_MARKS = {
        "高": "🔴",
        "中": "🟡",
        "低": "🟢"
    }

    def format_single(self, data: Dict, index: int = 1) -> str:
        """
        格式化单条消息

        Args:
            data: 解析后的消息数据
            index: 序号

        Returns:
            格式化后的消息字符串
        """
        msg_type = data.get("type", "通知")
        icon = self.TYPE_ICONS.get(msg_type, "📌")
        urgency = data.get("urgency", "低")
        urgency_mark = self.URGENCY_MARKS.get(urgency, "")

        lines = []

        # 标题行
        title = data.get("title") or self._extract_title(data.get("content", ""))
        leader = data.get("leader")

        if leader:
            lines.append(f"{index}️⃣ {urgency_mark}【{leader}】{icon} {msg_type}：{title}")
        else:
            lines.append(f"{index}️⃣ {urgency_mark}{icon} 【{msg_type}】{title}")

        # 时间
        if data.get("time"):
            lines.append(f"   ⏰ 时间：{data['time']}")

        # 截止时间
        if data.get("deadline"):
            lines.append(f"   ⏰ 截止：{data['deadline']}")

        # 地点
        if data.get("location"):
            lines.append(f"   📍 地点：{data['location']}")

        # 参会人员
        if data.get("participants"):
            lines.append(f"   👥 人员：{data['participants']}")

        # 内容摘要
        if data.get("content"):
            content = data["content"][:80] + "..." if len(data.get("content", "")) > 80 else data["content"]
            lines.append(f"   📌 内容：{content}")

        # 文件信息
        if data.get("file_name"):
            lines.append(f"   📎 文件：{data['file_name']}")

        return "\n".join(lines)

    def format_daily_summary(self, messages: List[Dict], stats: Dict = None) -> str:
        """
        格式化每日汇总

        Args:
            messages: 消息列表
            stats: 统计信息

        Returns:
            格式化后的汇总字符串
        """
        today = datetime.now().strftime("%Y-%m-%d")
        total = len(messages)

        lines = []
        lines.append(f"📋 今日信息汇总（{total}条）")
        lines.append(f"📅 {today}")
        lines.append("─" * 28)

        if total == 0:
            lines.append("暂无信息")
            return "\n".join(lines)

        # 按领导分组
        leaders_map = {}
        no_leader = []

        for msg in messages:
            leader = msg.get("leader")
            if leader:
                if leader not in leaders_map:
                    leaders_map[leader] = []
                leaders_map[leader].append(msg)
            else:
                no_leader.append(msg)

        index = 1

        # 先输出有领导标注的
        for leader, leader_msgs in leaders_map.items():
            for msg in leader_msgs:
                lines.append("")
                lines.append(self.format_single(msg, index))
                index += 1

        # 再输出未标注的
        if no_leader:
            lines.append("")
            lines.append("📌 【公共/未分类】")
            for msg in no_leader:
                lines.append("")
                lines.append(self.format_single(msg, index))
                index += 1

        # 添加统计信息
        if stats:
            lines.append("")
            lines.append("─" * 28)
            lines.append(f"📊 今日统计：会议 {stats.get('meetings', 0)} | 报送 {stats.get('submissions', 0)} | 紧急 {stats.get('urgent', 0)}")

        return "\n".join(lines)

    def format_brief(self, messages: List[Dict]) -> str:
        """
        格式化简要列表（用于快速查看）

        Args:
            messages: 消息列表

        Returns:
            简要格式字符串
        """
        if not messages:
            return "今日暂无信息"

        lines = ["📋 快速清单"]
        lines.append("─" * 20)

        for i, msg in enumerate(messages[:10], 1):  # 最多显示10条
            urgency = self.URGENCY_MARKS.get(msg.get("urgency", "低"), "")
            msg_type = msg.get("type", "通知")
            title = msg.get("title") or self._extract_title(msg.get("content", ""))
            time_info = msg.get("time") or msg.get("deadline") or ""

            leader = f"【{msg['leader']}】" if msg.get("leader") else ""
            lines.append(f"{i}. {urgency}{leader}{msg_type} | {title[:20]} | {time_info[:15]}")

        if len(messages) > 10:
            lines.append(f"... 还有 {len(messages) - 10} 条")

        return "\n".join(lines)

    def _extract_title(self, content: str) -> str:
        """从内容中提取标题"""
        if not content:
            return "无标题"

        # 尝试提取第一行或前30个字符
        first_line = content.split("\n")[0] if "\n" in content else content
        return first_line[:30] + "..." if len(first_line) > 30 else first_line


if __name__ == "__main__":
    formatter = Formatter()

    # 测试数据
    test_messages = [
        {
            "type": "会议",
            "title": "党支部委员会会议",
            "leader": "张总",
            "time": "明天 13:30",
            "location": "西部智谷B区6栋2单元602",
            "content": "讨论招商工作方案",
            "urgency": "中"
        },
        {
            "type": "报送",
            "title": "上会议题收集",
            "leader": None,
            "deadline": "今日17:00",
            "content": "各部门提交下周上会议题",
            "urgency": "高"
        }
    ]

    print(formatter.format_daily_summary(test_messages))
