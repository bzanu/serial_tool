#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
极简 PyQt5 串口调试助手  –  Windows 版
作者：kimi
"""

import sys, time
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QLabel, QComboBox,
                             QPushButton, QTextEdit, QLineEdit, QGridLayout,
                             QHBoxLayout, QVBoxLayout, QMessageBox)
from PyQt5.QtCore import QThread, pyqtSignal, Qt
from PyQt5.QtSerialPort import QSerialPort, QSerialPortInfo


class SerialThread(QThread):
    """后台串口读线程：收到数据 -> emit"""
    data_ready = pyqtSignal(bytes)

    def __init__(self, port: QSerialPort):
        super().__init__()
        self.port = port

    def run(self):
        while self.port.isOpen():
            if self.port.waitForReadyRead(200):          # 阻塞 200 ms
                data = self.port.readAll()
                if data:
                    self.data_ready.emit(data.data())    # QByteArray -> bytes


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("串口调试助手  (PyQt5)")
        self.resize(900, 600)

        # ---- 串口对象 ----
        self.serial = QSerialPort()
        self.serial.setBaudRate(115200)
        self.serial.readyRead.connect(self.on_ready_read)  # 其实没用，我们用线程

        # ---- UI ----
        self.init_ui()
        self.refresh_port()

    # ---------- UI 布局 ----------
    def init_ui(self):
        central = QWidget()
        self.setCentralWidget(central)

        # 顶部控件
        self.cb_port = QComboBox()
        self.cb_baud = QComboBox()
        self.cb_baud.addItems(["9600", "19200", "38400", "57600", "115200"])
        self.cb_baud.setCurrentText("115200")
        self.btn_open = QPushButton("打开串口")
        self.btn_open.setCheckable(True)
        self.btn_refresh = QPushButton("刷新")

        self.btn_open.toggled.connect(self.on_open_close)
        self.btn_refresh.clicked.connect(self.refresh_port)

        top_layout = QHBoxLayout()
        top_layout.addWidget(QLabel("端口:"))
        top_layout.addWidget(self.cb_port)
        top_layout.addWidget(QLabel("波特率:"))
        top_layout.addWidget(self.cb_baud)
        top_layout.addWidget(self.btn_open)
        top_layout.addWidget(self.btn_refresh)
        top_layout.addStretch()

        # 中间 接收区
        self.txt_recv = QTextEdit()
        self.txt_recv.setReadOnly(True)

        # 底部 发送区
        self.line_send = QLineEdit()
        self.line_send.setPlaceholderText("输入要发送的十六进制或字符串，支持 \\n \\x41 等转义")
        self.btn_send = QPushButton("发送")
        self.btn_send.clicked.connect(self.on_send)
        self.btn_clear = QPushButton("清空接收")
        self.btn_clear.clicked.connect(self.txt_recv.clear)

        send_layout = QHBoxLayout()
        send_layout.addWidget(self.line_send, 1)
        send_layout.addWidget(self.btn_send)
        send_layout.addWidget(self.btn_clear)

        # 主布局
        main = QVBoxLayout(central)
        main.addLayout(top_layout)
        main.addWidget(self.txt_recv, 1)
        main.addLayout(send_layout)

    # ---------- 功能 ----------
    def refresh_port(self):
        self.cb_port.clear()
        infos = QSerialPortInfo.availablePorts()
        for info in infos:
            self.cb_port.addItem(info.portName())

    def on_open_close(self, checked):
        if checked:
            port_name = self.cb_port.currentText()
            if not port_name:
                QMessageBox.warning(self, "提示", "没有可用串口！")
                self.btn_open.setChecked(False)
                return
            self.serial.setPortName(port_name)
            self.serial.setBaudRate(int(self.cb_baud.currentText()))
            ok = self.serial.open(QSerialPort.ReadWrite)
            if ok:
                self.btn_open.setText("关闭串口")
                # 启动后台读线程
                self.thread = SerialThread(self.serial)
                self.thread.data_ready.connect(self.append_recv)
                self.thread.start()
            else:
                QMessageBox.critical(self, "错误", "无法打开串口！\n可能被其它程序占用。")
                self.btn_open.setChecked(False)
        else:
            if self.serial.isOpen():
                self.serial.close()
            self.btn_open.setText("打开串口")

    def on_ready_read(self):
        # 保险：如果线程挂了，这里还能兜底
        self.append_recv(self.serial.readAll().data())

    def append_recv(self, data: bytes):
        """把收到的 bytes 按 hex + ascii 显示"""
        hex_part = data.hex(' ').upper()
        try:
            ascii_part = data.decode('utf-8', errors='replace')
        except:
            ascii_part = repr(data)[2:-1]
        ts = time.strftime('%H:%M:%S', time.localtime())
        s = f"[{ts}]  HEX: {hex_part}\n        ASC: {ascii_part}\n"
        self.txt_recv.append(s)

    def on_send(self):
        if not self.serial.isOpen():
            QMessageBox.warning(self, "提示", "请先打开串口！")
            return
        text = self.line_send.text()
        if not text:
            return
        # 支持两种模式：1. 原始字符串  2. 十六进制（空格分隔）
        try:
            if text.startswith('0x') or ' ' in text:
                # 按十六进制
                data = bytes.fromhex(text.replace(' ', ''))
            else:
                # 按字符串，支持 \n \r \t \x41 等转义
                data = text.encode('utf-8').decode('unicode_escape').encode('utf-8')
        except ValueError as e:
            QMessageBox.warning(self, "格式错误", f"无法解析输入：{e}")
            return
        self.serial.write(data)
        self.txt_recv.append(f"[发送] {data.hex(' ').upper()}\n")

    # ---------- 退出清理 ----------
    def closeEvent(self, event):
        if self.serial.isOpen():
            self.serial.close()
        event.accept()


# -------------------- main --------------------
if __name__ == '__main__':
    app = QApplication(sys.argv)
    w = MainWindow()
    w.show()
    sys.exit(app.exec_())