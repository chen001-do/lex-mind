@echo  off
:: natapp 启动脚本（由安装程序自动生成）
:: 双击此文件即可启动 natapp 隧道
::
:: 加入系统服务（开机自启）参考: "D:\PyCharm\PyCharmworkspace\LC-course\natapp.exe" -authtoken=a0cc234127ef3e42 -service help
:: 运行多条隧道: 仿照此文件，将 authtoken 替换为其他隧道的 token，另存为新文件运行
"D:\PyCharm\PyCharmworkspace\LC-course\natapp.exe" -authtoken=a0cc234127ef3e42
pause