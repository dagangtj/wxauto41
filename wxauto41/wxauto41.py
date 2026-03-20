# -*- coding: utf-8 -*-
"""
wxauto41 - 微信4.1自动化库 (前台pyautogui方案)
支持: 发消息/群发/@所有人/读联系人/读聊天列表/消息监听

依赖: pyautogui, pywin32, PIL
优势: 使用前台操作，更稳定可靠
"""
import pyautogui
import win32gui
import win32clipboard
import win32api
import win32con
import ctypes
import time
import re
import os
import json
from datetime import datetime
from PIL import Image
import win32ui

# 配置
pyautogui.FAILSAFE = False  # 禁用热角安全功能
pyautogui.PAUSE = 0.1  # 默认暂停时间

# 坐标比例配置（相对窗口位置）
INPUT_BOX_X_RATIO = 0.62  # 输入框X坐标比例
INPUT_BOX_Y_RATIO = 0.88  # 输入框Y坐标比例
CHAT_LIST_X_RATIO = 0.15  # 聊天列表X坐标比例
CHAT_LIST_Y_START_RATIO = 0.15  # 聊天列表Y起始比例


class WeChat:
    """微信4.1自动化控制器"""
    
    def __init__(self, debug=False):
        """
        初始化微信控制器
        :param debug: 是否启用调试模式（保存截图）
        """
        self.debug = debug
        self.hwnd = None
        self.rect = None  # (left, top, right, bottom)
        self.width = 0
        self.height = 0
        self._connect()
        
    def _connect(self):
        """连接微信窗口"""
        self.hwnd, self.rect = self._find_wechat_window()
        if not self.hwnd:
            raise RuntimeError('未找到微信4.1窗口，请确认微信已登录并处于前台')
        l, t, r, b = self.rect
        self.width = r - l
        self.height = b - t
        print(f'[微信] 已连接 hwnd={self.hwnd}, 尺寸={self.width}x{self.height}')
        
    def _find_wechat_window(self):
        """查找微信主窗口"""
        windows = []
        def callback(hwnd, _):
            if win32gui.IsWindowVisible(hwnd):
                title = win32gui.GetWindowText(hwnd)
                class_name = win32gui.GetClassName(hwnd)
                # 微信4.1使用Qt框架
                if '微信' in title and 'Qt' in class_name:
                    rect = win32gui.GetWindowRect(hwnd)
                    l, t, r, b = rect
                    area = (r - l) * (b - t)
                    # 过滤掉太小的窗口（可能是弹窗）
                    if area > 100000:
                        windows.append((area, hwnd, rect))
        win32gui.EnumWindows(callback, None)
        if not windows:
            return None, None
        windows.sort(reverse=True)
        _, hwnd, rect = windows[0]
        return hwnd, rect
        
    def _activate_window(self):
        """激活微信窗口到前台"""
        if not self.hwnd:
            return False
        # 使用Alt+Tab方式激活（绕过Windows限制）
        ctypes.windll.user32.keybd_event(0x12, 0, 0, 0)  # Alt按下
        ctypes.windll.user32.SetForegroundWindow(self.hwnd)
        ctypes.windll.user32.keybd_event(0x12, 0, 2, 0)  # Alt释放
        time.sleep(0.5)
        return True
        
    def _get_window_rect(self):
        """获取当前窗口位置（实时更新）"""
        if self.hwnd:
            self.rect = win32gui.GetWindowRect(self.hwnd)
            l, t, r, b = self.rect
            self.width = r - l
            self.height = b - t
        return self.rect
        
    def _set_clipboard(self, text):
        """设置剪贴板文本（带重试）"""
        for i in range(5):
            try:
                win32clipboard.OpenClipboard()
                win32clipboard.EmptyClipboard()
                # 使用Unicode格式
                win32clipboard.SetClipboardData(win32clipboard.CF_UNICODETEXT, text)
                win32clipboard.CloseClipboard()
                time.sleep(0.1)
                return True
            except Exception as e:
                try:
                    win32clipboard.CloseClipboard()
                except:
                    pass
                time.sleep(0.2)
        return False
        
    def _get_clipboard(self):
        """获取剪贴板文本"""
        try:
            win32clipboard.OpenClipboard()
            data = win32clipboard.GetClipboardData(win32clipboard.CF_UNICODETEXT)
            win32clipboard.CloseClipboard()
            return data
        except:
            try:
                win32clipboard.CloseClipboard()
            except:
                pass
            return None
            
    def _click(self, x_ratio, y_ratio):
        """点击窗口内相对位置"""
        self._get_window_rect()
        l, t, r, b = self.rect
        x = l + int(self.width * x_ratio)
        y = t + int(self.height * y_ratio)
        pyautogui.click(x, y)
        time.sleep(0.2)
        
    def _click_abs(self, x, y):
        """点击绝对坐标"""
        pyautogui.click(x, y)
        time.sleep(0.2)
        
    def _input_box_pos(self):
        """获取输入框坐标"""
        self._get_window_rect()
        l, t, r, b = self.rect
        x = l + int(self.width * INPUT_BOX_X_RATIO)
        y = t + int(self.height * INPUT_BOX_Y_RATIO)
        return x, y
        
    def _screenshot(self, filename=None):
        """截图（调试用）"""
        if not self.debug and not filename:
            return
        self._get_window_rect()
        l, t, r, b = self.rect
        w, h = r - l, b - t
        
        hwndDC = win32gui.GetWindowDC(self.hwnd)
        mfcDC = win32ui.CreateDCFromHandle(hwndDC)
        saveDC = mfcDC.CreateCompatibleDC()
        saveBitMap = win32ui.CreateBitmap()
        saveBitMap.CreateCompatibleBitmap(mfcDC, w, h)
        saveDC.SelectObject(saveBitMap)
        ctypes.windll.user32.PrintWindow(self.hwnd, saveDC.GetSafeHdc(), 3)
        
        bmpinfo = saveBitMap.GetInfo()
        bmpstr = saveBitMap.GetBitmapBits(True)
        img = Image.frombuffer('RGB', (bmpinfo['bmWidth'], bmpinfo['bmHeight']), 
                               bmpstr, 'raw', 'BGRX', 0, 1)
        
        if filename:
            img.save(filename)
        if self.debug:
            ts = datetime.now().strftime('%H%M%S')
            img.save(f'wechat/debug_{ts}.png')
            
        win32gui.DeleteObject(saveBitMap.GetHandle())
        saveDC.DeleteDC()
        mfcDC.DeleteDC()
        win32gui.ReleaseDC(self.hwnd, hwndDC)
        return img

    # ==================== 核心功能 ====================
    
    def SendMsg(self, msg, who=None, at_all=False):
        """
        发送文字消息
        :param msg: 消息内容
        :param who: 接收人（None则发送到当前聊天）
        :param at_all: 是否在群聊中@所有人
        :return: bool 是否成功
        """
        try:
            # 激活窗口
            self._activate_window()
            
            # 如果需要打开特定聊天
            if who:
                if not self._open_chat(who):
                    print(f'[错误] 无法打开聊天: {who}')
                    return False
            
            # 点击输入框
            input_x, input_y = self._input_box_pos()
            pyautogui.click(input_x, input_y)
            time.sleep(0.3)
            
            # @所有人
            if at_all:
                self._set_clipboard('@')
                pyautogui.hotkey('ctrl', 'v')
                time.sleep(0.8)
                # 选择"所有人"
                pyautogui.press('down')
                time.sleep(0.2)
                pyautogui.press('enter')
                time.sleep(0.3)
            
            # 输入消息
            if msg:
                self._set_clipboard(msg)
                pyautogui.hotkey('ctrl', 'v')
                time.sleep(0.3)
            
            # 发送
            pyautogui.press('enter')
            time.sleep(0.5)
            
            print(f'[发送] {who or "当前聊天"}: {repr(msg[:50])}')
            return True
            
        except Exception as e:
            print(f'[错误] SendMsg失败: {e}')
            return False
            
    def AtAll(self, who, msg=''):
        """
        在群聊中@所有人
        :param who: 群名称
        :param msg: 附加消息
        :return: bool 是否成功
        """
        return self.SendMsg(msg, who=who, at_all=True)
        
    def Broadcast(self, msg, targets=None, delay=1.0):
        """
        群发消息
        :param msg: 消息内容
        :param targets: 目标列表（None则发给所有最近联系人）
        :param delay: 每条消息间隔（秒）
        :return: dict {目标: 是否成功}
        """
        # 如果没有指定目标，获取最近聊天列表
        if targets is None:
            chats = self.GetChatList()
            targets = [c['name'] for c in chats if c['name'] not in ('腾讯新闻', '微信团队')]
            print(f'[群发] 未指定目标，使用最近{len(targets)}个联系人')
        
        results = {}
        for who in targets:
            ok = self.SendMsg(msg, who=who)
            results[who] = ok
            time.sleep(delay)
            
        success = sum(1 for v in results.values() if v)
        print(f'[群发完成] {success}/{len(targets)} 成功')
        return results
        
    def SendToGroup(self, group_name, msg, at_all=False):
        """
        发送消息到群聊
        :param group_name: 群名称
        :param msg: 消息内容
        :param at_all: 是否@所有人
        :return: bool 是否成功
        """
        return self.SendMsg(msg, who=group_name, at_all=at_all)
        
    def SendToFriend(self, friend_name, msg):
        """
        发送消息给好友
        :param friend_name: 好友名称
        :param msg: 消息内容
        :return: bool 是否成功
        """
        return self.SendMsg(msg, who=friend_name, at_all=False)

    # ==================== 搜索和打开聊天 ====================
    
    def _open_chat(self, who):
        """
        打开指定聊天（使用Ctrl+F搜索）
        :param who: 联系人/群名称
        :return: bool 是否成功
        """
        try:
            # 激活窗口
            self._activate_window()
            
            # 先检查当前是否已经是目标聊天
            # （可以通过检查聊天标题，但这里简化处理）
            
            # 打开搜索
            pyautogui.hotkey('ctrl', 'f')
            time.sleep(0.6)
            
            # 输入搜索内容
            self._set_clipboard(who)
            pyautogui.hotkey('ctrl', 'v')
            time.sleep(1.0)
            
            # 按Enter选择第一个结果
            pyautogui.press('enter')
            time.sleep(0.8)
            
            # 按Escape关闭搜索框（如果有）
            pyautogui.press('esc')
            time.sleep(0.3)
            
            return True
            
        except Exception as e:
            print(f'[错误] _open_chat失败: {e}')
            pyautogui.press('esc')
            return False
            
    def SearchAndOpen(self, who):
        """
        搜索并打开聊天（公共API）
        :param who: 联系人/群名称
        :return: bool 是否成功
        """
        return self._open_chat(who)

    # ==================== 获取列表 ====================
    
    def GetChatList(self, max_chats=20):
        """
        获取当前聊天列表
        注意：由于使用前台pyautogui方案，这里返回的是通过UI自动化或缓存的数据
        实际实现可能需要结合截图OCR或其他方式
        
        :param max_chats: 最大返回数量
        :return: list [{'name':名称, 'last_msg':最后消息, 'time':时间}]
        """
        # 确保在聊天列表页面
        self._activate_window()
        time.sleep(0.5)
        
        chats = []
        try:
            # 尝试从缓存文件读取（如果有其他脚本维护）
            cache_file = 'wechat/chats_list.json'
            if os.path.exists(cache_file):
                with open(cache_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        return data[:max_chats]
                    elif isinstance(data, dict) and 'chats' in data:
                        return data['chats'][:max_chats]
        except Exception as e:
            print(f'[警告] 读取聊天列表缓存失败: {e}')
            
        # 如果没有缓存，返回空列表
        # 用户可以通过其他方式（如uia_bot）获取并保存到缓存
        return chats
        
    def GetContacts(self, max_contacts=100):
        """
        获取通讯录联系人列表
        注意：同GetChatList，依赖缓存或需要UI自动化配合
        
        :param max_contacts: 最大返回数量
        :return: list [名称1, 名称2, ...]
        """
        contacts = []
        try:
            cache_file = 'wechat/contacts_list.json'
            if os.path.exists(cache_file):
                with open(cache_file, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                    if isinstance(data, list):
                        return data[:max_contacts]
                    elif isinstance(data, dict) and 'contacts' in data:
                        return data['contacts'][:max_contacts]
        except Exception as e:
            print(f'[警告] 读取联系人缓存失败: {e}')
            
        return contacts
        
    def SaveChatListToCache(self, chats):
        """
        保存聊天列表到缓存（供其他脚本使用）
        :param chats: 聊天列表
        """
        try:
            os.makedirs('wechat', exist_ok=True)
            with open('wechat/chats_list.json', 'w', encoding='utf-8') as f:
                json.dump(chats, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f'[错误] 保存聊天列表失败: {e}')
            
    def SaveContactsToCache(self, contacts):
        """
        保存联系人到缓存（供其他脚本使用）
        :param contacts: 联系人列表
        """
        try:
            os.makedirs('wechat', exist_ok=True)
            with open('wechat/contacts_list.json', 'w', encoding='utf-8') as f:
                json.dump(contacts, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f'[错误] 保存联系人失败: {e}')

    # ==================== 消息监听 ====================
    
    def ListenNewMessages(self, callback, interval=3.0, filter_names=None):
        """
        监听新消息（简易轮询方案）
        注意：此方案通过定期截图+OCR或配合uia_bot使用
        
        :param callback: 回调函数 callback(name, msg, is_at_me)
        :param interval: 检查间隔（秒）
        :param filter_names: 只监听指定名称（None则监听所有）
        """
        print(f'[监听] 开始监听新消息，间隔{interval}秒，Ctrl+C停止')
        print(f'[监听] 注意：此功能需要配合UI自动化或OCR使用')
        
        last_msgs = {}
        
        try:
            while True:
                try:
                    # 尝试从缓存读取当前聊天列表
                    chats = self.GetChatList()
                    
                    for chat in chats:
                        name = chat.get('name', '')
                        msg = chat.get('last_msg', '')
                        
                        # 过滤
                        if filter_names and name not in filter_names:
                            continue
                            
                        # 检查是否有新消息（通过未读标记或消息变化）
                        # 简单方案：检查消息内容变化
                        if name in last_msgs:
                            if last_msgs[name] != msg and msg:
                                # 判断是否@我
                                is_at = '@' in msg or '有人@我' in msg
                                callback(name, msg, is_at)
                                
                        last_msgs[name] = msg
                        
                except Exception as e:
                    print(f'[监听错误] {e}')
                    
                time.sleep(interval)
                
        except KeyboardInterrupt:
            print('[监听] 已停止')

    # ==================== 工具方法 ====================
    
    def IsWindowValid(self):
        """检查微信窗口是否仍然有效"""
        if not self.hwnd:
            return False
        return win32gui.IsWindow(self.hwnd) and win32gui.IsWindowVisible(self.hwnd)
        
    def Reconnect(self):
        """重新连接微信窗口"""
        print('[重连] 尝试重新连接微信窗口...')
        try:
            self._connect()
            return True
        except Exception as e:
            print(f'[重连失败] {e}')
            return False
            
    def ClickChatAt(self, index):
        """
        点击聊天列表第N个聊天（从0开始）
        :param index: 索引
        """
        self._activate_window()
        self._get_window_rect()
        l, t, r, b = self.rect
        
        # 估算聊天列表项的位置
        x = l + int(self.width * 0.15)
        y = t + int(self.height * 0.15) + (index * 60)  # 假设每项60像素
        
        pyautogui.click(x, y)
        time.sleep(0.5)
        
    def ScrollChatList(self, direction='down', times=1):
        """
        滚动聊天列表
        :param direction: 'up' 或 'down'
        :param times: 滚动次数
        """
        self._activate_window()
        self._get_window_rect()
        l, t, r, b = self.rect
        
        # 移动到聊天列表区域
        x = l + int(self.width * 0.15)
        y = t + int(self.height * 0.4)
        pyautogui.moveTo(x, y)
        
        for _ in range(times):
            if direction == 'down':
                pyautogui.scroll(-3)
            else:
                pyautogui.scroll(3)
            time.sleep(0.2)


# ==================== 快捷函数 ====================

def send_message(who, msg, at_all=False):
    """快速发送消息（无需实例化类）"""
    wx = WeChat()
    return wx.SendMsg(msg, who=who, at_all=at_all)
    
def send_to_group(group_name, msg, at_all=False):
    """快速发送群消息"""
    wx = WeChat()
    return wx.SendToGroup(group_name, msg, at_all=at_all)
    
def broadcast(msg, targets=None):
    """快速群发"""
    wx = WeChat()
    return wx.Broadcast(msg, targets=targets)


# ==================== 测试 ====================

if __name__ == '__main__':
    import sys
    
    if len(sys.argv) < 2:
        print("用法: python wxauto41.py <命令> [参数]")
        print("命令:")
        print("  send <谁> <消息>  - 发送消息")
        print("  atall <群名> [消息] - @所有人")
        print("  test              - 测试连接")
        sys.exit(1)
        
    cmd = sys.argv[1]
    
    if cmd == 'test':
        wx = WeChat(debug=True)
        print(f"窗口句柄: {wx.hwnd}")
        print(f"窗口尺寸: {wx.width}x{wx.height}")
        wx._screenshot('wechat/test_screenshot.png')
        print("截图已保存到 wechat/test_screenshot.png")
        
    elif cmd == 'send' and len(sys.argv) >= 4:
        who = sys.argv[2]
        msg = sys.argv[3]
        wx = WeChat()
        wx.SendMsg(msg, who=who)
        
    elif cmd == 'atall' and len(sys.argv) >= 3:
        group = sys.argv[2]
        msg = sys.argv[3] if len(sys.argv) > 3 else ''
        wx = WeChat()
        wx.AtAll(group, msg)
        
    else:
        print("参数错误")
