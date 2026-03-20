# -*- coding: utf-8 -*-
"""
示例：群发消息
"""
from wxauto41 import WeChat

wx = WeChat()

# 群发列表
targets = [
    '文件传输助手',
    '理想',
    'ideals'
]

msg = '这是一条群发消息，测试wxauto41功能'

# 执行群发
results = wx.Broadcast(msg, targets)

# 查看结果
print('\n发送结果:')
for name, success in results.items():
    status = '✓' if success else '✗'
    print(f'{status} {name}')
