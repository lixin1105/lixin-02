#!/bin/bash
echo "========================"
echo "  智慧农业系统启动脚本  "
echo "========================"

# 检查是否为root用户
if [ "$(id -u)" != "0" ]; then
    echo "错误：请使用sudo运行此脚本！"
    exit 1
fi

# 进入项目目录
cd "$(dirname "$0")"

# 安装依赖
echo "第一步：安装系统依赖..."
apt update && apt install -y python3-pip python3-dev git libopenblas-dev libatlas-base-dev python3-opencv python3-pyqt5

echo "第二步：安装Python依赖..."
pip3 install -r requirements.txt

# 创建templates目录（如果不存在）
if [ ! -d "templates" ]; then
    mkdir templates
    echo "创建templates目录成功"
fi

# 初始化数据库（新增）
echo "第三步：初始化数据库..."
python3 db_utils.py

# 启动Web后端（后台运行）
echo "第四步：启动Web后端服务..."
nohup python3 backend.py > backend.log 2>&1 &
echo "Web服务已启动，访问地址：http://$(hostname -I | awk '{print $1}'):5000"

# 启动触摸屏界面
echo "第五步：启动触摸屏界面..."
python3 touchscreen_ui.py

# 清理后台进程
echo "系统停止中，清理进程..."
pkill -f backend.py
pkill -f touchscreen_ui.py
echo "系统已停止"