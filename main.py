import sys
import json
import time
import threading
import winsound
from datetime import datetime
from pathlib import Path

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit, QSpinBox, QDoubleSpinBox, QCheckBox,
    QDialog, QTextEdit, QTabWidget, QProgressBar, QMessageBox, QFileDialog,
    QGroupBox, QFormLayout, QAction, QMenu, QSystemTrayIcon, QMenu
)
from PyQt5.QtGui import QFont, QColor, QPainter, QPixmap, QIcon, QPalette
from PyQt5.QtCore import (
    Qt, QThread, pyqtSignal, QTimer, QRect, QPoint, QEvent
)

import pynput
from pynput.keyboard import Key, Listener as KeyboardListener
from pynput.mouse import Button, Listener as MouseListener

class ClickCounter(QMainWindow):
    update_count_signal = pyqtSignal(float, int)
    update_stats_signal = pyqtSignal(dict)
    target_reached_signal = pyqtSignal()
    
    def __init__(self):
        super().__init__()
        # 设置窗口图标
        self.setWindowIcon(QIcon('window.ico'))
        # 初始化计数器状态
        self.current_count = 0.0
        self.click_count = 0
        self.is_counting = True
        self.last_click_time = 0
        self.click_timestamps = []
        
        # 初始化设置
        self.settings = {
            'hotkey': None,
            'hotkey_name': '未设置',
            'increment': 1.0,
            'debounce': 100,  # 毫秒
            'target': 1000,
            'global_hotkey': True,
            'topmost': True,
            'minimize_to_tray': True
        }
        
        # 加载设置
        self.load_settings()
        
        # 初始化界面
        self.init_ui()
        
        # 初始化事件监听器
        self.start_listeners()
        
        # 连接信号槽
        self.update_count_signal.connect(self.update_count_display)
        self.target_reached_signal.connect(self.on_target_reached)
    
    def init_ui(self):
        # 设置窗口
        self.setWindowTitle('多功能点击计数器')
        self.setGeometry(100, 100, 400, 400)
        
        # 设置窗口置顶
        if self.settings['topmost']:
            self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
        
        # 创建中央部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # 创建主布局
        main_layout = QVBoxLayout(central_widget)
        
        # 创建计数显示区域
        count_display_widget = self.create_count_display()
        main_layout.addWidget(count_display_widget)
        
        # 创建控制按钮区域
        control_widget = self.create_control_buttons()
        main_layout.addWidget(control_widget)
        
        # 创建进度区域
        progress_widget = self.create_progress_area()
        main_layout.addWidget(progress_widget)
        
        # 创建设置按钮
        settings_button = QPushButton('设置')
        settings_button.clicked.connect(self.show_settings_dialog)
        main_layout.addWidget(settings_button)
        
        # 创建数据查看按钮
        data_button = QPushButton('查看数据')
        data_button.clicked.connect(self.show_data_dialog)
        main_layout.addWidget(data_button)
        
        # 创建系统托盘
        self.create_system_tray()
    
    def create_count_display(self):
        widget = QGroupBox('计数器')
        layout = QVBoxLayout()
        
        # 当前计数显示
        self.count_label = QLabel('0')
        font = QFont()
        font.setPointSize(48)
        font.setBold(True)
        self.count_label.setFont(font)
        self.count_label.setAlignment(Qt.AlignCenter)
        self.count_label.setStyleSheet('color: #007acc;')
        layout.addWidget(self.count_label)
        
        # 点击次数显示
        self.click_count_label = QLabel(f'点击次数: 0')
        self.click_count_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.click_count_label)
        
        # 已绑定按键显示
        self.hotkey_label = QLabel(f'已绑定: {self.settings["hotkey_name"]}')
        self.hotkey_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.hotkey_label)
        
        widget.setLayout(layout)
        return widget
    
    def create_control_buttons(self):
        widget = QWidget()
        layout = QHBoxLayout()
        
        # 开始/暂停按钮
        self.toggle_button = QPushButton('暂停')
        self.toggle_button.clicked.connect(self.toggle_counting)
        layout.addWidget(self.toggle_button)
        
        # 重置按钮
        reset_button = QPushButton('重置')
        reset_button.clicked.connect(self.reset_count)
        layout.addWidget(reset_button)
        
        # 保存会话按钮
        save_button = QPushButton('保存会话')
        save_button.clicked.connect(self.save_session)
        layout.addWidget(save_button)
        
        # 加载会话按钮
        load_button = QPushButton('加载会话')
        load_button.clicked.connect(self.load_session)
        layout.addWidget(load_button)
        
        widget.setLayout(layout)
        return widget
    
    def create_progress_area(self):
        widget = QGroupBox('目标进度')
        layout = QVBoxLayout()
        
        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)
        
        # 进度百分比
        self.progress_label = QLabel('进度: 0%')
        self.progress_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(self.progress_label)
        
        widget.setLayout(layout)
        return widget
    
    def create_system_tray(self):
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        
        self.tray_icon = QSystemTrayIcon(self)
        # 设置系统托盘图标
        self.tray_icon.setIcon(QIcon('logo.ico'))
        
        # 创建托盘菜单
        tray_menu = QMenu(self)
        
        show_action = QAction('显示窗口', self)
        show_action.triggered.connect(self.show)
        tray_menu.addAction(show_action)
        
        quit_action = QAction('退出', self)
        quit_action.triggered.connect(self.quit_application)
        tray_menu.addAction(quit_action)
        
        self.tray_icon.setContextMenu(tray_menu)
        self.tray_icon.activated.connect(self.on_tray_icon_activated)
        self.tray_icon.show()
    
    def show_settings_dialog(self):
        dialog = QDialog(self)
        dialog.setWindowTitle('设置')
        dialog.setGeometry(200, 200, 300, 300)
        
        layout = QVBoxLayout(dialog)
        
        # 按键绑定设置
        key_group = QGroupBox('按键绑定')
        key_layout = QVBoxLayout()
        
        key_button = QPushButton(f'设置热键 ({self.settings["hotkey_name"]})')
        key_button.clicked.connect(lambda: self.capture_hotkey(dialog))
        key_layout.addWidget(key_button)
        
        global_hotkey_check = QCheckBox('启用全局热键')
        global_hotkey_check.setChecked(self.settings['global_hotkey'])
        global_hotkey_check.stateChanged.connect(
            lambda state: self.settings.update({'global_hotkey': bool(state)}))
        key_layout.addWidget(global_hotkey_check)
        
        key_group.setLayout(key_layout)
        layout.addWidget(key_group)
        
        # 计数设置
        count_group = QGroupBox('计数设置')
        count_layout = QFormLayout()
        
        # 增量值
        self.increment_spin = QDoubleSpinBox()
        self.increment_spin.setRange(-1000.0, 1000.0)
        self.increment_spin.setDecimals(2)
        self.increment_spin.setValue(self.settings['increment'])
        self.increment_spin.valueChanged.connect(
            lambda value: self.settings.update({'increment': value}))
        count_layout.addRow('增量值:', self.increment_spin)
        
        # 点击间隔
        self.debounce_spin = QSpinBox()
        self.debounce_spin.setRange(0, 10000)
        self.debounce_spin.setValue(self.settings['debounce'])
        self.debounce_spin.setSuffix(' ms')
        self.debounce_spin.valueChanged.connect(
            lambda value: self.settings.update({'debounce': value}))
        count_layout.addRow('点击间隔:', self.debounce_spin)
        
        # 目标值
        self.target_spin = QDoubleSpinBox()
        self.target_spin.setRange(1, 1000000)
        self.target_spin.setValue(self.settings['target'])
        self.target_spin.valueChanged.connect(
            lambda value: self.settings.update({'target': value}))
        count_layout.addRow('目标值:', self.target_spin)
        
        count_group.setLayout(count_layout)
        layout.addWidget(count_group)
        
        # 窗口设置
        window_group = QGroupBox('窗口设置')
        window_layout = QVBoxLayout()
        
        topmost_check = QCheckBox('窗口置顶')
        topmost_check.setChecked(self.settings['topmost'])
        topmost_check.stateChanged.connect(self.toggle_topmost)
        window_layout.addWidget(topmost_check)
        
        tray_check = QCheckBox('最小化到托盘')
        tray_check.setChecked(self.settings['minimize_to_tray'])
        tray_check.stateChanged.connect(
            lambda state: self.settings.update({'minimize_to_tray': bool(state)}))
        window_layout.addWidget(tray_check)
        
        window_group.setLayout(window_layout)
        layout.addWidget(window_group)
        
        # 保存按钮
        save_button = QPushButton('保存设置')
        save_button.clicked.connect(lambda: self.save_settings(dialog))
        layout.addWidget(save_button)
        
        dialog.exec_()
    
    def show_data_dialog(self):
        dialog = QDialog(self)
        dialog.setWindowTitle('数据统计')
        dialog.setGeometry(200, 200, 500, 400)
        
        layout = QVBoxLayout(dialog)
        
        # 创建标签页
        tab_widget = QTabWidget()
        
        # 基本统计标签页
        stats_widget = QWidget()
        stats_layout = QVBoxLayout(stats_widget)
        
        self.stats_text = QTextEdit()
        self.stats_text.setReadOnly(True)
        stats_layout.addWidget(self.stats_text)
        
        # 复制按钮
        copy_button = QPushButton('复制统计信息')
        copy_button.clicked.connect(self.copy_stats)
        stats_layout.addWidget(copy_button)
        
        tab_widget.addTab(stats_widget, '基本统计')
        
        # 时间戳标签页
        timestamps_widget = QWidget()
        timestamps_layout = QVBoxLayout(timestamps_widget)
        
        self.timestamps_text = QTextEdit()
        self.timestamps_text.setReadOnly(True)
        self.timestamps_text.setLineWrapMode(QTextEdit.NoWrap)
        timestamps_layout.addWidget(self.timestamps_text)
        
        tab_widget.addTab(timestamps_widget, '点击时间戳')
        
        layout.addWidget(tab_widget)
        
        # 导出按钮
        export_button = QPushButton('导出数据')
        export_button.clicked.connect(self.export_data)
        layout.addWidget(export_button)
        
        # 更新统计信息
        self.update_stats_display()
        
        dialog.exec_()
    
    def capture_hotkey(self, dialog):
        # 显示提示对话框，但不阻塞主线程
        self.hotkey_dialog = QDialog(self)
        self.hotkey_dialog.setWindowTitle('捕获热键')
        self.hotkey_dialog.setGeometry(300, 300, 300, 150)
        
        layout = QVBoxLayout(self.hotkey_dialog)
        label = QLabel('请按任意键或鼠标按钮作为计数器的触发键，按Esc取消')
        label.setAlignment(Qt.AlignCenter)
        layout.addWidget(label)
        
        # 创建临时监听器线程
        self.hotkey_capture_thread = HotkeyCaptureThread(self)
        self.hotkey_capture_thread.hotkey_captured.connect(self.on_hotkey_captured)
        self.hotkey_capture_thread.finished.connect(self.on_hotkey_capture_finished)
        
        # 显示对话框并启动捕获线程
        self.hotkey_dialog.show()
        self.hotkey_capture_thread.start()
    
    def on_hotkey_captured(self, hotkey_type, hotkey_value):
        # 处理捕获到的热键
        if hotkey_type == 'cancel':
            # 取消捕获
            return
        
        # 设置热键
        self.settings['hotkey'] = (hotkey_type, hotkey_value)
        if hotkey_type == 'keyboard':
            self.settings['hotkey_name'] = self.get_key_name(hotkey_value)
        else:
            self.settings['hotkey_name'] = self.get_button_name(hotkey_value)
        self.hotkey_label.setText(f'已绑定: {self.settings["hotkey_name"]}')
    
    def on_hotkey_capture_finished(self):
        # 捕获完成后关闭对话框
        if hasattr(self, 'hotkey_dialog') and self.hotkey_dialog.isVisible():
            self.hotkey_dialog.close()
    
    def start_listeners(self):
        # 创建键盘和鼠标监听器线程
        self.keyboard_thread = KeyboardThread(self)
        self.mouse_thread = MouseThread(self)
        
        # 连接信号
        self.keyboard_thread.key_pressed.connect(self.handle_key_press)
        self.mouse_thread.button_clicked.connect(self.handle_mouse_click)
        
        # 启动线程
        self.keyboard_thread.start()
        self.mouse_thread.start()
    
    def stop_listeners(self):
        if hasattr(self, 'keyboard_thread'):
            self.keyboard_thread.stop()
            self.keyboard_thread.wait()
        if hasattr(self, 'mouse_thread'):
            self.mouse_thread.stop()
            self.mouse_thread.wait()
    
    def handle_key_press(self, key):
        # 检查是否是绑定的热键
        if self.settings['hotkey'] and self.settings['hotkey'][0] == 'keyboard' and self.settings['hotkey'][1] == key:
            self.increment_count()
    
    def handle_mouse_click(self, button):
        # 检查是否是绑定的鼠标按钮
        if self.settings['hotkey'] and self.settings['hotkey'][0] == 'mouse' and self.settings['hotkey'][1] == button:
            self.increment_count()
    
    def increment_count(self):
        # 检查是否暂停计数
        if not self.is_counting:
            return
        
        # 检查点击间隔
        current_time = time.time() * 1000  # 毫秒
        if current_time - self.last_click_time < self.settings['debounce']:
            return
        
        # 更新计数值
        self.current_count += self.settings['increment']
        self.click_count += 1
        self.last_click_time = current_time
        self.click_timestamps.append(current_time)
        
        # 发送信号更新UI
        self.update_count_signal.emit(self.current_count, self.click_count)
        
        # 检查是否达到目标
        if self.current_count >= self.settings['target']:
            self.target_reached_signal.emit()
    
    def update_count_display(self, count, click_count):
        # 更新计数显示
        self.count_label.setText(f'{count:.2f}')
        self.click_count_label.setText(f'点击次数: {click_count}')
        
        # 更新进度
        progress = min(100, int((count / self.settings['target']) * 100))
        self.progress_bar.setValue(progress)
        self.progress_label.setText(f'进度: {progress}%')
        
        # 视觉反馈
        self.visual_feedback()
    
    def visual_feedback(self):
        # 简单的视觉反馈：改变标签颜色然后恢复
        original_color = self.count_label.styleSheet()
        self.count_label.setStyleSheet('color: #ff0000;')
        
        # 使用定时器恢复原始颜色
        QTimer.singleShot(100, lambda: self.count_label.setStyleSheet(original_color))
    
    def on_target_reached(self):
        # 视觉提示：进度条变绿
        self.progress_bar.setStyleSheet('QProgressBar { background-color: #ccffcc; }')
        
        # 声音提示
        try:
            winsound.Beep(1000, 500)
        except:
            pass
        
        # 提示对话框
        QMessageBox.information(self, '目标达成', f'恭喜！您已达到目标值 {self.settings["target"]}')
        
        # 重置进度条样式
        QTimer.singleShot(2000, lambda: self.progress_bar.setStyleSheet(''))
    
    def toggle_counting(self):
        self.is_counting = not self.is_counting
        self.toggle_button.setText('暂停' if self.is_counting else '开始')
        
        # 视觉反馈
        if not self.is_counting:
            self.count_label.setStyleSheet('color: #ff6600;')
        else:
            self.count_label.setStyleSheet('color: #007acc;')
    
    def reset_count(self):
        # 确认重置
        reply = QMessageBox.question(self, '确认重置', '确定要重置计数吗？',
                                     QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
        
        if reply == QMessageBox.Yes:
            self.current_count = 0.0
            self.click_count = 0
            self.click_timestamps = []
            self.update_count_display(self.current_count, self.click_count)
    
    def toggle_topmost(self, state):
        self.settings['topmost'] = bool(state)
        if state:
            self.setWindowFlags(self.windowFlags() | Qt.WindowStaysOnTopHint)
        else:
            self.setWindowFlags(self.windowFlags() & ~Qt.WindowStaysOnTopHint)
        self.show()
    
    def on_tray_icon_activated(self, reason):
        if reason == QSystemTrayIcon.Trigger:
            if self.isHidden():
                self.show()
            else:
                self.hide()
    
    def minimizeEvent(self, event):
        if self.settings['minimize_to_tray'] and QSystemTrayIcon.isSystemTrayAvailable():
            self.hide()
            event.ignore()
        else:
            event.accept()
    
    def closeEvent(self, event):
        if self.settings['minimize_to_tray'] and QSystemTrayIcon.isSystemTrayAvailable():
            self.hide()
            event.ignore()
        else:
            self.quit_application()
    
    def quit_application(self):
        # 保存设置
        self.save_settings()
        
        # 停止监听器
        self.stop_listeners()
        
        # 退出应用
        QApplication.quit()
    
    def save_settings(self, dialog=None):
        try:
            with open('settings.json', 'w', encoding='utf-8') as f:
                # 转换不可序列化的对象
                serializable_settings = self.settings.copy()
                if serializable_settings['hotkey']:
                    # 将热键转换为字符串表示
                    if serializable_settings['hotkey'][0] == 'keyboard':
                        serializable_settings['hotkey'] = ('keyboard', self.get_key_name(serializable_settings['hotkey'][1]))
                    else:
                        serializable_settings['hotkey'] = ('mouse', self.get_button_name(serializable_settings['hotkey'][1]))
                
                json.dump(serializable_settings, f, ensure_ascii=False, indent=2)
            
            if dialog:
                QMessageBox.information(dialog, '成功', '设置已保存')
        except Exception as e:
            error_msg = f'保存设置失败: {str(e)}'
            if dialog:
                QMessageBox.critical(dialog, '错误', error_msg)
            else:
                QMessageBox.critical(self, '错误', error_msg)
    
    def load_settings(self):
        try:
            if Path('settings.json').exists():
                with open('settings.json', 'r', encoding='utf-8') as f:
                    loaded_settings = json.load(f)
                    
                    # 恢复热键设置
                    if 'hotkey' in loaded_settings and loaded_settings['hotkey']:
                        # 这里简化处理，实际应该根据字符串表示恢复原始对象
                        pass
                    
                    # 合并设置
                    self.settings.update(loaded_settings)
        except Exception as e:
            QMessageBox.warning(self, '警告', f'加载设置失败: {str(e)}')
    
    def save_session(self):
        try:
            # 准备会话数据
            session_data = {
                'current_count': self.current_count,
                'click_count': self.click_count,
                'click_timestamps': self.click_timestamps,
                'save_time': datetime.now().isoformat()
            }
            
            # 显示文件保存对话框
            file_path, _ = QFileDialog.getSaveFileName(
                self, '保存会话', '', '会话文件 (*.json)')
            
            if file_path:
                with open(file_path, 'w', encoding='utf-8') as f:
                    json.dump(session_data, f, ensure_ascii=False, indent=2)
                
                QMessageBox.information(self, '成功', '会话已保存')
        except Exception as e:
            QMessageBox.critical(self, '错误', f'保存会话失败: {str(e)}')
    
    def load_session(self):
        try:
            # 显示文件打开对话框
            file_path, _ = QFileDialog.getOpenFileName(
                self, '加载会话', '', '会话文件 (*.json)')
            
            if file_path:
                with open(file_path, 'r', encoding='utf-8') as f:
                    session_data = json.load(f)
                
                # 恢复会话数据
                self.current_count = session_data.get('current_count', 0.0)
                self.click_count = session_data.get('click_count', 0)
                self.click_timestamps = session_data.get('click_timestamps', [])
                
                # 更新UI
                self.update_count_display(self.current_count, self.click_count)
                
                QMessageBox.information(self, '成功', '会话已加载')
        except Exception as e:
            QMessageBox.critical(self, '错误', f'加载会话失败: {str(e)}')
    
    def update_stats_display(self):
        # 计算统计信息
        avg_per_click = self.current_count / self.click_count if self.click_count > 0 else 0
        
        # 计算点击速率
        click_rate_minute = 0
        click_rate_hour = 0
        estimated_time = "N/A"
        
        if len(self.click_timestamps) >= 2:
            # 获取最近10次点击计算速率
            recent_timestamps = self.click_timestamps[-min(10, len(self.click_timestamps)):]
            time_diff = recent_timestamps[-1] - recent_timestamps[0]
            
            if time_diff > 0:
                clicks_per_second = (len(recent_timestamps) - 1) / (time_diff / 1000)
                click_rate_minute = clicks_per_second * 60
                click_rate_hour = clicks_per_second * 3600
                
                # 计算预计完成时间
                remaining = max(0, self.settings['target'] - self.current_count)
                if remaining > 0 and clicks_per_second > 0:
                    clicks_needed = remaining / self.settings['increment'] if self.settings['increment'] != 0 else float('inf')
                    seconds_needed = clicks_needed / clicks_per_second
                    hours, remainder = divmod(seconds_needed, 3600)
                    minutes, seconds = divmod(remainder, 60)
                    estimated_time = f"{int(hours)}h {int(minutes)}m {int(seconds)}s"
        
        # 构建统计文本
        stats_text = f"""统计信息：

最终计数: {self.current_count:.2f}
总点击次数: {self.click_count}
平均每次点击值: {avg_per_click:.2f}

点击速率：
每分钟: {click_rate_minute:.2f}
每小时: {click_rate_hour:.2f}

预计完成时间: {estimated_time}

目标值: {self.settings['target']}
进度: {min(100, int((self.current_count / self.settings['target']) * 100))}%
        """
        
        self.stats_text.setText(stats_text)
        
        # 更新时间戳显示
        timestamps_text = "点击时间戳 (毫秒):\n"
        for i, timestamp in enumerate(self.click_timestamps):
            # 转换为可读时间
            readable_time = datetime.fromtimestamp(timestamp / 1000).strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]
            timestamps_text += f"{i+1}. {timestamp} ({readable_time})\n"
        
        self.timestamps_text.setText(timestamps_text)
    
    def copy_stats(self):
        # 复制统计信息到剪贴板
        clipboard = QApplication.clipboard()
        clipboard.setText(self.stats_text.toPlainText())
        QMessageBox.information(self, '成功', '统计信息已复制到剪贴板')
    
    def export_data(self):
        try:
            # 显示文件保存对话框
            file_path, _ = QFileDialog.getSaveFileName(
                self, '导出数据', '', '文本文件 (*.txt);;CSV文件 (*.csv)')
            
            if file_path:
                if file_path.endswith('.csv'):
                    # 导出为CSV
                    with open(file_path, 'w', encoding='utf-8') as f:
                        # 写入统计信息
                        f.write("统计信息\n")
                        f.write(f"最终计数,{self.current_count}\n")
                        f.write(f"总点击次数,{self.click_count}\n")
                        f.write(f"平均每次点击值,{self.current_count / self.click_count if self.click_count > 0 else 0}\n")
                        f.write("\n点击时间戳\n")
                        f.write("序号,时间戳,可读时间\n")
                        
                        for i, timestamp in enumerate(self.click_timestamps):
                            readable_time = datetime.fromtimestamp(timestamp / 1000).strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]
                            f.write(f"{i+1},{timestamp},{readable_time}\n")
                else:
                    # 导出为TXT
                    with open(file_path, 'w', encoding='utf-8') as f:
                        f.write(self.stats_text.toPlainText())
                        f.write("\n\n")
                        f.write(self.timestamps_text.toPlainText())
                
                QMessageBox.information(self, '成功', '数据已导出')
        except Exception as e:
            QMessageBox.critical(self, '错误', f'导出数据失败: {str(e)}')
    
    def get_key_name(self, key):
        # 获取按键的可读名称
        try:
            return key.char
        except AttributeError:
            return str(key).replace('Key.', '')
    
    def get_button_name(self, button):
        # 获取鼠标按钮的可读名称
        return str(button).replace('Button.', '')

class KeyboardThread(QThread):
    key_pressed = pyqtSignal(object)
    
    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent
        self.running = False
    
    def run(self):
        self.running = True
        
        def on_press(key):
            if self.running and self.parent.settings['global_hotkey']:
                self.key_pressed.emit(key)
        
        def on_release(key):
            return self.running
        
        with KeyboardListener(on_press=on_press, on_release=on_release) as listener:
            listener.join()
    
    def stop(self):
        self.running = False

class MouseThread(QThread):
    button_clicked = pyqtSignal(object)
    
    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent
        self.running = False
    
    def run(self):
        self.running = True
        
        def on_click(x, y, button, pressed):
            if self.running and pressed and self.parent.settings['global_hotkey']:
                self.button_clicked.emit(button)
            return self.running
        
        with MouseListener(on_click=on_click) as listener:
            listener.join()
    
    def stop(self):
        self.running = False

class HotkeyCaptureThread(QThread):
    hotkey_captured = pyqtSignal(str, object)
    
    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent
        self.running = False
        self.keyboard_listener = None
        self.mouse_listener = None
    
    def run(self):
        self.running = True
        
        # 键盘监听函数
        def on_key_press(key):
            if self.running:
                if key == Key.esc:
                    # 取消捕获
                    self.hotkey_captured.emit('cancel', None)
                    self.stop()
                    return False
                
                # 捕获到热键
                self.hotkey_captured.emit('keyboard', key)
                self.stop()
                return False
            return True
        
        # 鼠标监听函数
        def on_mouse_click(x, y, button, pressed):
            if self.running and pressed:
                # 捕获到鼠标按钮
                self.hotkey_captured.emit('mouse', button)
                self.stop()
                return False
            return True
        
        # 创建并启动监听器
        try:
            self.keyboard_listener = KeyboardListener(on_press=on_key_press)
            self.mouse_listener = MouseListener(on_click=on_mouse_click)
            
            self.keyboard_listener.start()
            self.mouse_listener.start()
            
            # 等待任意一个监听器结束
            self.keyboard_listener.join()
            self.mouse_listener.join()
        except Exception as e:
            print(f"热键捕获错误: {e}")
            self.stop()
    
    def stop(self):
        self.running = False
        
        # 停止监听器
        if self.keyboard_listener:
            try:
                self.keyboard_listener.stop()
            except:
                pass
        
        if self.mouse_listener:
            try:
                self.mouse_listener.stop()
            except:
                pass
        
        self.quit()

def main():
    # 确保中文正常显示
    app = QApplication(sys.argv)
    
    # 设置应用样式
    app.setStyle('Fusion')
    
    # 创建主窗口
    window = ClickCounter()
    window.show()
    
    # 运行应用
    sys.exit(app.exec_())

if __name__ == '__main__':
    main()