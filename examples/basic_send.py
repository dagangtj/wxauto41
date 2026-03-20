# -*- coding: utf-8 -*-
"""
示例：基础发送
"""
from wxauto41 import WeChat

wx = WeChat()

# 发送给好友
wx.SendMsg('你好，这是一条测试消息', '文件传输助手')

# 发送给群
# wx.SendMsg('大家好', '群名称')

# @所有人
# wx.AtAll('开会通知', '群名称')

# 群发
# targets = ['好友1', '好友2', '群名称']
# wx.Broadcast('群发测试', targets)
