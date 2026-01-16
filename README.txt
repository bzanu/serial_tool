这是一份由PyQT5制作而成的极简串口调试助手，可以在windows10/11环境下进行使用，直接执行源码即可。
在使用本代码之前，需要建立虚拟的python环境，终端中可以执行以下指令

python -m venv venv
venv\Scripts\activate

pip install pyqt5 pyserial

另外一种方法就是打包成exe可执行文件，做成exe之后只需要双击exe直接就能运行，不需要特定的环境，终端中执行以下指令
pip install pyinstaller
pyinstaller -F -w -n 串口助手 uart_tool.py