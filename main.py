# -*- coding: utf-8 -*-
"""
会议安排布置器 - 主程序
监听微信消息，自动提取整理，生成清单汇总
"""

import sys
import re
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, str(Path(__file__).parent))

from bot.wechat_bot import WeChatBot, extract_leader_tag
from parser.message_parser import MessageParser
from storage.database import Database
from output.formatter import Formatter


class MeetingArranger:
    """会议安排布置器主类"""

    def __init__(self):
        self.bot = WeChatBot()
        self.parser = MessageParser()
        self.db = Database()
        self.formatter = Formatter()

        # 配置
        self.send_to = None  # 整理后的信息发送给谁

    def start(self):
        """启动服务"""
        print("=" * 40)
        print("📋 会议安排布置器 v1.0")
        print("=" * 40)
        print()

        # 启动微信机器人
        if not self.bot.start():
            print("❌ 启动失败")
            return

        print("✅ 机器人启动成功")
        print()
        print("使用说明：")
        print("  - 消息会自动解析并整理")
        print("  - 发送「今日汇总」查看当日清单")
        print("  - 发送「清空」清空今日记录")
        print()
        print("开始监听消息...")
        print("-" * 40)

        # 开始监听
        self.bot.listen(self.handle_message)

    def handle_message(self, msg):
        """
        处理收到的消息

        Args:
            msg: 微信消息对象
        """
        try:
            content = msg.content.strip()
            sender = msg.sender

            # 处理指令
            if self._handle_command(content, sender):
                return

            # 提取领导标注
            leader, clean_text = extract_leader_tag(content)

            # 检查是否有文件
            if hasattr(msg, 'files') and msg.files:
                # 处理文件消息
                for file_path in msg.files:
                    self._process_file(file_path, leader, sender)
            else:
                # 处理文本消息
                self._process_text(clean_text, leader, sender)

        except Exception as e:
            print(f"❌ 处理消息失败: {e}")

    def _handle_command(self, content: str, sender: str) -> bool:
        """
        处理指令

        Returns:
            是否为指令
        """
        content_lower = content.lower().strip()

        # 今日汇总
        if content_lower in ["今日汇总", "清单", "汇总", "list"]:
            messages = self.db.get_today_messages()
            stats = self.db.get_stats()
            summary = self.formatter.format_daily_summary(messages, stats)
            self.bot.send_message(sender, summary)
            return True

        # 简要列表
        if content_lower in ["简要", "brief"]:
            messages = self.db.get_today_messages()
            brief = self.formatter.format_brief(messages)
            self.bot.send_message(sender, brief)
            return True

        # 清空
        if content_lower in ["清空", "清除", "clear"]:
            self.db.clear_today()
            self.bot.send_message(sender, "✅ 已清空今日记录")
            return True

        # 帮助
        if content_lower in ["帮助", "help", "?"]:
            help_text = """
📋 会议安排布置器 - 使用说明

指令：
  今日汇总 - 查看今日完整清单
  简要 - 查看简要列表
  清空 - 清空今日记录

标注领导：
  @张总 消息内容
  或在消息前加领导姓名

支持文件：
  Word / Excel / PPT / PDF
            """
            self.bot.send_message(sender, help_text)
            return True

        return False

    def _process_text(self, text: str, leader: str, sender: str):
        """处理文本消息"""
        print(f"📩 收到消息: {text[:50]}...")

        # 解析消息
        parsed = self.parser.parse_text(text, leader)

        # 保存到数据库
        msg_id = self.db.save_message(parsed)
        print(f"✅ 已保存 (ID: {msg_id})")

        # 格式化单条消息
        formatted = self.formatter.format_single(parsed)

        # 发送整理结果
        response = f"✅ 已整理：\n\n{formatted}"
        self.bot.send_message(sender, response)

    def _process_file(self, file_path: str, leader: str, sender: str):
        """处理文件消息"""
        print(f"📎 收到文件: {file_path}")

        # 解析文件
        parsed = self.parser.parse_file(file_path, leader)

        # 保存到数据库
        msg_id = self.db.save_message(parsed)
        print(f"✅ 已保存 (ID: {msg_id})")

        # 格式化并发送
        formatted = self.formatter.format_single(parsed)
        response = f"✅ 文件已解析：\n\n{formatted}"
        self.bot.send_message(sender, response)

    def stop(self):
        """停止服务"""
        print("正在停止服务...")
        self.bot.stop()
        self.db.close()
        print("服务已停止")


def main():
    """主入口"""
    try:
        app = MeetingArranger()
        app.start()
    except KeyboardInterrupt:
        print("\n用户中断")
        if 'app' in locals():
            app.stop()
    except Exception as e:
        print(f"❌ 错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
