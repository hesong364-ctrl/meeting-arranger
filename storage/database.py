# -*- coding: utf-8 -*-
"""
数据存储模块 - SQLite
存储解析后的消息，支持查询和汇总
"""

import sqlite3
import json
from pathlib import Path
from datetime import datetime, date
from typing import List, Optional

# 数据库文件路径
DB_PATH = Path(__file__).parent.parent / "data" / "messages.db"


class Database:
    def __init__(self):
        self.conn = None
        self._init_db()

    def _init_db(self):
        """初始化数据库"""
        # 确保数据目录存在
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)

        self.conn = sqlite3.connect(str(DB_PATH))
        self.conn.row_factory = sqlite3.Row

        # 创建消息表
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS messages (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                type TEXT NOT NULL,
                title TEXT,
                leader TEXT,
                time TEXT,
                deadline TEXT,
                location TEXT,
                participants TEXT,
                content TEXT,
                urgency TEXT,
                raw_text TEXT,
                file_name TEXT,
                file_type TEXT,
                source TEXT,
                created_at DATE DEFAULT (date('now')),
                parsed_at TEXT
            )
        """)

        self.conn.commit()

    def save_message(self, parsed_data: dict, source: str = "wechat") -> int:
        """
        保存解析后的消息

        Args:
            parsed_data: 解析后的消息数据
            source: 来源 (wechat / manual)

        Returns:
            插入的记录 ID
        """
        cursor = self.conn.execute("""
            INSERT INTO messages (
                type, title, leader, time, deadline, location,
                participants, content, urgency, raw_text,
                file_name, file_type, source, parsed_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            parsed_data.get("type", "通知"),
            parsed_data.get("title"),
            parsed_data.get("leader"),
            parsed_data.get("time"),
            parsed_data.get("deadline"),
            parsed_data.get("location"),
            parsed_data.get("participants"),
            parsed_data.get("content"),
            parsed_data.get("urgency", "低"),
            parsed_data.get("raw_text"),
            parsed_data.get("file_name"),
            parsed_data.get("file_type"),
            source,
            parsed_data.get("parsed_at", datetime.now().isoformat())
        ))

        self.conn.commit()
        return cursor.lastrowid

    def get_today_messages(self, leader: str = None) -> List[dict]:
        """
        获取今日消息

        Args:
            leader: 按领导筛选（可选）

        Returns:
            消息列表
        """
        if leader:
            cursor = self.conn.execute("""
                SELECT * FROM messages
                WHERE created_at = date('now') AND leader = ?
                ORDER BY urgency DESC, parsed_at DESC
            """, (leader,))
        else:
            cursor = self.conn.execute("""
                SELECT * FROM messages
                WHERE created_at = date('now')
                ORDER BY urgency DESC, parsed_at DESC
            """)

        return [dict(row) for row in cursor.fetchall()]

    def get_messages_by_date(self, date_str: str, leader: str = None) -> List[dict]:
        """
        获取指定日期的消息

        Args:
            date_str: 日期字符串 (YYYY-MM-DD)
            leader: 按领导筛选（可选）

        Returns:
            消息列表
        """
        if leader:
            cursor = self.conn.execute("""
                SELECT * FROM messages
                WHERE created_at = ? AND leader = ?
                ORDER BY urgency DESC, parsed_at DESC
            """, (date_str, leader))
        else:
            cursor = self.conn.execute("""
                SELECT * FROM messages
                WHERE created_at = ?
                ORDER BY urgency DESC, parsed_at DESC
            """, (date_str,))

        return [dict(row) for row in cursor.fetchall()]

    def get_all_leaders(self) -> List[str]:
        """获取所有领导列表"""
        cursor = self.conn.execute("""
            SELECT DISTINCT leader FROM messages
            WHERE leader IS NOT NULL AND created_at = date('now')
        """)
        return [row["leader"] for row in cursor.fetchall()]

    def get_stats(self) -> dict:
        """获取统计信息"""
        cursor = self.conn.execute("""
            SELECT
                COUNT(*) as total,
                SUM(CASE WHEN type = '会议' THEN 1 ELSE 0 END) as meetings,
                SUM(CASE WHEN type = '报送' THEN 1 ELSE 0 END) as submissions,
                SUM(CASE WHEN urgency = '高' THEN 1 ELSE 0 END) as urgent
            FROM messages
            WHERE created_at = date('now')
        """)
        row = cursor.fetchone()
        return dict(row) if row else {"total": 0, "meetings": 0, "submissions": 0, "urgent": 0}

    def clear_today(self):
        """清空今日消息（慎用）"""
        self.conn.execute("DELETE FROM messages WHERE created_at = date('now')")
        self.conn.commit()

    def close(self):
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()


if __name__ == "__main__":
    db = Database()

    # 测试插入
    test_data = {
        "type": "会议",
        "title": "党支部委员会会议",
        "leader": "张总",
        "time": "明天 13:30",
        "location": "西部智谷B区6栋2单元602",
        "content": "讨论招商工作方案",
        "urgency": "中"
    }

    db.save_message(test_data)
    print("今日消息:", db.get_today_messages())
    print("统计:", db.get_stats())
