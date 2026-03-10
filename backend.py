from flask import Flask, render_template, jsonify
from flask_socketio import SocketIO, emit
import threading
import time
from sensor_utils import read_sensor_data
from insect_detect import detect_insect, release_camera
from motor_utils import motor_on, motor_off, cleanup
from config import (WEB_HOST, WEB_PORT, TEMP_THRESHOLD_ON, TEMP_THRESHOLD_OFF,
                    ALARM_TEMP_HIGH, ALARM_TEMP_LOW, ALARM_HUMID_HIGH, ALARM_HUMID_LOW,
                    ALARM_PRESSURE_HIGH, ALARM_PRESSURE_LOW)
# 新增数据库导入
import db_utils

# 初始化数据库（新增）
db_utils.init_database()

# 初始化Flask
app = Flask(__name__)
app.config['SECRET_KEY'] = 'agri_system_2026'
socketio = SocketIO(app, cors_allowed_origins="*")

# 全局状态
sensor_data = {"temperature": 0, "humidity": 0, "pressure": 0}
insect_data = {"detections": [], "timestamp": ""}
motor_status = {"status": "off"}
# 新增：报警状态（避免重复报警）
alarm_flags = {
    "temp_high": False,
    "temp_low": False,
    "humid_high": False,
    "humid_low": False,
    "pressure_high": False,
    "pressure_low": False
}

# ---------------------- 后台线程 ----------------------
def sensor_collect_thread():
    """传感器数据采集线程（新增数据库插入+报警检测）"""
    global sensor_data, alarm_flags
    while True:
        data = read_sensor_data()
        if data:
            sensor_data = data
            # 1. 插入数据库
            db_utils.insert_sensor_data(
                data["temperature"],
                data["humidity"],
                data["pressure"]
            )
            # 2. 检测报警条件
            check_and_trigger_alarm(data)
            # 3. 推送至前端
            socketio.emit('sensor_update', sensor_data)
        time.sleep(2)

def check_and_trigger_alarm(data):
    """检测并触发报警（新增核心函数）"""
    global alarm_flags
    temp = data["temperature"]
    humid = data["humidity"]
    pressure = data["pressure"]
    
    # 温度过高报警
    if temp > ALARM_TEMP_HIGH and not alarm_flags["temp_high"]:
        db_utils.insert_alarm_log("温度过高", f"{temp}℃")
        socketio.emit('alarm_update', {"type": "温度过高", "value": f"{temp}℃"})
        alarm_flags["temp_high"] = True
    elif temp <= ALARM_TEMP_HIGH and alarm_flags["temp_high"]:
        alarm_flags["temp_high"] = False
    
    # 温度过低报警
    if temp < ALARM_TEMP_LOW and not alarm_flags["temp_low"]:
        db_utils.insert_alarm_log("温度过低", f"{temp}℃")
        socketio.emit('alarm_update', {"type": "温度过低", "value": f"{temp}℃"})
        alarm_flags["temp_low"] = True
    elif temp >= ALARM_TEMP_LOW and alarm_flags["temp_low"]:
        alarm_flags["temp_low"] = False
    
    # 湿度过高报警
    if humid > ALARM_HUMID_HIGH and not alarm_flags["humid_high"]:
        db_utils.insert_alarm_log("湿度过高", f"{humid}%")
        socketio.emit('alarm_update', {"type": "湿度过高", "value": f"{humid}%"})
        alarm_flags["humid_high"] = True
    elif humid <= ALARM_HUMID_HIGH and alarm_flags["humid_high"]:
        alarm_flags["humid_high"] = False
    
    # 湿度过低报警
    if humid < ALARM_HUMID_LOW and not alarm_flags["humid_low"]:
        db_utils.insert_alarm_log("湿度过低", f"{humid}%")
        socketio.emit('alarm_update', {"type": "湿度过低", "value": f"{humid}%"})
        alarm_flags["humid_low"] = True
    elif humid >= ALARM_HUMID_LOW and alarm_flags["humid_low"]:
        alarm_flags["humid_low"] = False
    
    # 气压过高报警
    if pressure > ALARM_PRESSURE_HIGH and not alarm_flags["pressure_high"]:
        db_utils.insert_alarm_log("气压过高", f"{pressure}hPa")
        socketio.emit('alarm_update', {"type": "气压过高", "value": f"{pressure}hPa"})
        alarm_flags["pressure_high"] = True
    elif pressure <= ALARM_PRESSURE_HIGH and alarm_flags["pressure_high"]:
        alarm_flags["pressure_high"] = False
    
    # 气压过低报警
    if pressure < ALARM_PRESSURE_LOW and not alarm_flags["pressure_low"]:
        db_utils.insert_alarm_log("气压过低", f"{pressure}hPa")
        socketio.emit('alarm_update', {"type": "气压过低", "value": f"{pressure}hPa"})
        alarm_flags["pressure_low"] = True
    elif pressure >= ALARM_PRESSURE_LOW and alarm_flags["pressure_low"]:
        alarm_flags["pressure_low"] = False

def insect_detect_thread():
    """昆虫识别线程"""
    global insect_data
    while True:
        detections, _ = detect_insect()
        insect_data = {
            "detections": detections,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        }
        socketio.emit('insect_update', insect_data)  # 推送至前端
        time.sleep(1)

def auto_control_thread():
    """自动控制线程（新增设备操作记录）"""
    global motor_status
    while True:
        # 温度超过阈值开启电机
        if sensor_data["temperature"] > TEMP_THRESHOLD_ON and motor_status["status"] == "off":
            motor_status = motor_on()
            # 记录设备操作（自动触发）
            db_utils.insert_device_control("电机", "启动", "自动")
            socketio.emit('motor_update', motor_status)
        # 温度低于阈值关闭电机
        elif sensor_data["temperature"] < TEMP_THRESHOLD_OFF and motor_status["status"] == "on":
            motor_status = motor_off()
            # 记录设备操作（自动触发）
            db_utils.insert_device_control("电机", "停止", "自动")
            socketio.emit('motor_update', motor_status)
        time.sleep(5)

# ---------------------- Web接口（新增数据库查询接口） ----------------------
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/api/data')
def get_data():
    return jsonify({
        "sensor": sensor_data,
        "insect": insect_data,
        "motor": motor_status,
        "latest_sensor": db_utils.get_latest_sensor_data(10),  # 新增最新10条数据
        "alarms": db_utils.get_alarm_logs()  # 新增未处理报警
    })

# 新增：获取历史传感器数据接口
@app.route('/api/history_sensor')
def get_history_sensor():
    limit = request.args.get('limit', 20)
    return jsonify(db_utils.get_latest_sensor_data(int(limit)))

# 新增：获取报警记录接口
@app.route('/api/alarms')
def get_alarms():
    unhandled = request.args.get('unhandled', 'true') == 'true'
    return jsonify(db_utils.get_alarm_logs(unhandled))

# 新增：标记报警已处理接口
@app.route('/api/handle_alarm/<int:alarm_id>', methods=['POST'])
def handle_alarm(alarm_id):
    result = db_utils.mark_alarm_handled(alarm_id)
    return jsonify({"success": result})

# ---------------------- WebSocket事件（修改电机控制，新增操作记录） ----------------------
@socketio.on('motor_control')
def handle_motor_control(data):
    """处理电机控制指令（新增手动操作记录）"""
    global motor_status
    if data['action'] == 'on':
        motor_status = motor_on()
        # 记录设备操作（手动触发）
        db_utils.insert_device_control("电机", "启动", "手动")
    else:
        motor_status = motor_off()
        # 记录设备操作（手动触发）
        db_utils.insert_device_control("电机", "停止", "手动")
    emit('motor_update', motor_status)

# ---------------------- 启动函数 ----------------------
if __name__ == "__main__":
    try:
        # 启动后台线程
        threading.Thread(target=sensor_collect_thread, daemon=True).start()
        threading.Thread(target=insect_detect_thread, daemon=True).start()
        threading.Thread(target=auto_control_thread, daemon=True).start()
        
        # 启动Web服务
        socketio.run(app, host=WEB_HOST, port=WEB_PORT, debug=False)
    finally:
        # 程序退出时清理资源
        release_camera()
        cleanup()