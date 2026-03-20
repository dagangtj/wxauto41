# -*- coding: utf-8 -*-
"""
示例：@所有人
"""
from wxauto41 import WeChat

wx = WeChat()

# 在指定群里@所有人
wx.AtAll('今晚8点开会，请准时参加', 'ideals、理想')
