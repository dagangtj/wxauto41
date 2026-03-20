# -*- coding: utf-8 -*-
"""
wxauto41 - 微信4.1自动化（简单稳定版）
基于前台pyautogui，确保消息送达
"""
import pyautogui
import win32gui
import win32clipboard
import ctypes
import time
import re

pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0.2

class WeChat:
    def __init__(self):
        self.hwnd, self.rect = self._find_wechat()
        if not self.hwnd:
            raise RuntimeError('微信未运行')
        self.l, self.t, self.r, self.b = self.rect
        self.w = self.r - self.l
        self.h = self.b - self.t
        
    def _find_wechat(self):
        wins = []
        def cb(h, _):
            if win32gui.IsWindowVisible(h):
                title = win32gui.GetWindowText(h)
                if '微信' in title:
                    rect = win32gui.GetWindowRect(h)
                    l,t,r,b = rect
                    area = (r-l)*(b-t)
                    wins.append((area, h, rect))
        win32gui.EnumWindows(cb, None)
        if not wins:
            return None, None
        wins.sort(reverse=True)
        _, hwnd, rect = wins[0]
        return hwnd, rect
    
    def _activate(self):
        """激活微信窗口到前台"""
        ctypes.windll.user32.keybd_event(0x12, 0, 0, 0)  # Alt
        ctypes.windll.user32.SetForegroundWindow(self.hwnd)
        ctypes.windll.user32.keybd_event(0x12, 0, 2, 0)
        time.sleep(0.5)
    
    def _set_clipboard(self, text):
        for _ in range(3):
            try:
                win32clipboard.OpenClipboard()
                win32clipboard.EmptyClipboard()
                win32clipboard.SetClipboardData(win32clipboard.CF_UNICODETEXT, text)
                win32clipboard.CloseClipboard()
                return True
            except:
                time.sleep(0.3)
        return False
    
    def SendMsg(self, msg, who):
        """发送消息给指定联系人/群"""
        self._activate()
        
        # 搜索
        pyautogui.hotkey('ctrl', 'f')
        time.sleep(0.5)
        self._set_clipboard(who)
        pyautogui.hotkey('ctrl', 'v')
        time.sleep(1.0)
        pyautogui.press('enter')
        time.sleep(0.8)
        
        # 点击输入框
        input_x = self.l + int(self.w * 0.62)
        input_y = self.t + int(self.h * 0.88)
        pyautogui.click(input_x, input_y)
        time.sleep(0.3)
        
        # 输入并发送
        self._set_clipboard(msg)
        pyautogui.hotkey('ctrl', 'v')
        time.sleep(0.3)
        pyautogui.press('enter')
        time.sleep(0.5)
        
        print(f'已发送给 {who}: {msg[:30]}')
        return True
    
    def AtAll(self, msg, who):
        """在群里@所有人"""
        self._activate()
        
        # 打开群
        pyautogui.hotkey('ctrl', 'f')
        time.sleep(0.5)
        self._set_clipboard(who)
        pyautogui.hotkey('ctrl', 'v')
        time.sleep(1.0)
        pyautogui.press('enter')
        time.sleep(0.8)
        
        # 点击输入框
        input_x = self.l + int(self.w * 0.62)
        input_y = self.t + int(self.h * 0.88)
        pyautogui.click(input_x, input_y)
        time.sleep(0.3)
        
        # @所有人
        pyautogui.typewrite('@', interval=0.01)
        time.sleep(0.8)
        
        # 找"所有人"选项
        pyautogui.typewrite('suoyou', interval=0.01)  # 输入拼音
        time.sleep(0.5)
        pyautogui.press('enter')
        time.sleep(0.3)
        
        # 附加消息
        if msg:
            pyautogui.typewrite(msg, interval=0.01)
            time.sleep(0.3)
        
        pyautogui.press('enter')
        time.sleep(0.5)
        
        print(f'@所有人消息已发到 {who}')
        return True
    
    def Broadcast(self, msg, targets):
        """群发消息"""
        results = {}
        for who in targets:
            try:
                self.SendMsg(msg, who)
                results[who] = True
            except Exception as e:
                print(f'发送给{who}失败: {e}')
                results[who] = False
            time.sleep(1.0)
        return results

# 测试
if __name__ == '__main__':
    wx = WeChat()
    # 测试发给文件传输助手
    wx.SendMsg('简单版测试', '文件传输助手')
