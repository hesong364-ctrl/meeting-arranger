# -*- coding: utf-8 -*-
"""
微信机器人模块 - 基于 WeChatFerry
监听微信群消息，自动提取整理
"""

import time
import re
from pathlib import Path

try:
    from wcferry import Wcf, WxMsg
except ImportError:
    print("请先安装 wcferry: pip install wcferry")
    exit(1)

# 配置文件路径
CONFIG_DIR = Path(__file__).parent.parent / "config"
SECRETS_FILE = CONFIG_DIR / "secrets.yaml"
SETTINGS_FILE = CONFIG_DIR / "settings.yaml"


class WeChatBot:
    def __init__(self):
        self.wcf = None
        self.config = self.load_config()

    def load_config(self):
        """加载配置文件"""
        import yaml
        config = {}

        if SETTINGS_FILE.exists():
            with open(SETTINGS_FILE, "r", encoding="utf-8") as f:
                config = yaml.safe_load(f) or {}

        return config

    def start(self):
        """启动机器人"""
        print("正在启动微信机器人...")
        self.wcf = Wcf()

        # 检查登录状态
        if not self.wcf.is_login():
            print("请先扫码登录微信！")
            return False

        print(f"登录成功！当前用户: {self.wcf.get_self_wxid()}")
        return True

    def listen(self, callback):
        """监听消息"""
        print("开始监听消息...")

        # 获取要监听的群列表
        listen_groups = self.config.get("listen_groups", [])

        while self.wcf.is_receiving():
            msg = self.wcf.get_msg()
            if msg:
                # 过滤群消息
                if self.should_process(msg, listen_groups):
                    callback(msg)
            time.sleep(0.1)

    def should_process(self, msg: WxMsg, listen_groups: list) -> bool:
        """判断是否需要处理该消息"""
        # 处理私聊
        if msg.from_room():
            # 群消息 - 检查是否在监听列表
            room_name = self.get_room_name(msg.roomid)
            return any(g in room_name for g in listen_groups)
        else:
            # 私聊消息 - 都处理
            return True

    def get_room_name(self, room_id: str) -> str:
        """获取群名称"""
        try:
            contacts = self.wcf.get_contacts()
            for contact in contacts:
                if contact.get("wxid") == room_id:
                    return contact.get("name", "")
        except:
            pass
        return ""

    def send_message(self, to: str, content: str):
        """发送消息"""
        self.wcf.send_text(content, to)

    def stop(self):
        """停止机器人"""
        if self.wcf:
            self.wcf.disable_recv_msg()


def extract_leader_tag(text: str) -> tuple:
    """提取领导标注，如 @张总"""
    pattern = r'@(\S+)'
    match = re.search(pattern, text)
    if match:
        leader = match.group(1)
        # 移除标注后的文本
        clean_text = re.sub(pattern, '', text).strip()
        return leader, clean_text
    return None, text


if __name__ == "__main__":
    bot = WeChatBot()
    if bot.start():
        def handle_message(msg):
            print(f"收到消息: {msg.content}")

            # 提取领导标注
            leader, clean_text = extract_leader_tag(msg.content)
            if leader:
                print(f"标注领导: {leader}")

        bot.listen(handle_message)
