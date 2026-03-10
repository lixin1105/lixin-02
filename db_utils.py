import sqlite3
import time
import os
from datetime import datetime

# 数据库文件路径
DB_FILE = "agri_system.db"

def init_database():
    """初始化数据库，创建三张表"""
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()
    
    # 1. 创建环境监测数据表 sensor_data
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS sensor_data (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        temperature REAL NOT NULL,
        humidity REAL NOT NULL,
        pressure REAL NOT NULL,
        collect_time TIMESTAMP NOT NULL
    )
    ''')
    
    # 2. 创建设备控制记录表 device_control
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS device_control (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        device_name VARCHAR(50) NOT NULL,
        action VARCHAR(20) NOT NULL,
        trigger_type VARCHAR(20) NOT NULL,
        operate_time TIMESTAMP NOT NULL
    )
    ''')
    
    # 3. 创建报警记录表 alarm_log
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS alarm_log (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        alarm_type VARCHAR(30) NOT NULL,
        alarm_value VARCHAR(20) NOT NULL,
        alarm_time TIMESTAMP NOT NULL,
        is_handled BOOLEAN NOT NULL DEFAULT 0
    )
    ''')
    
    conn.commit()
    conn.close()
    print("数据库初始化成功，表创建完成！")

def insert_sensor_data(temperature, humidity, pressure):
    """插入环境监测数据"""
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        collect_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute('''
        INSERT INTO sensor_data (temperature, humidity, pressure, collect_time)
        VALUES (?, ?, ?, ?)
        ''', (temperature, humidity, pressure, collect_time))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"插入传感器数据失败: {e}")
        return False

def insert_device_control(device_name, action, trigger_type):
    """插入设备控制记录"""
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        operate_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute('''
        INSERT INTO device_control (device_name, action, trigger_type, operate_time)
        VALUES (?, ?, ?, ?)
        ''', (device_name, action, trigger_type, operate_time))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"插入设备控制记录失败: {e}")
        return False

def insert_alarm_log(alarm_type, alarm_value, is_handled=False):
    """插入报警记录"""
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        alarm_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        cursor.execute('''
        INSERT INTO alarm_log (alarm_type, alarm_value, alarm_time, is_handled)
        VALUES (?, ?, ?, ?)
        ''', (alarm_type, alarm_value, alarm_time, is_handled))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"插入报警记录失败: {e}")
        return False

def get_latest_sensor_data(limit=10):
    """获取最新的传感器数据（用于前端展示历史趋势）"""
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        cursor.execute('''
        SELECT temperature, humidity, pressure, collect_time 
        FROM sensor_data 
        ORDER BY collect_time DESC 
        LIMIT ?
        ''', (limit,))
        data = cursor.fetchall()
        conn.close()
        # 转换为列表字典格式
        result = []
        for item in data:
            result.append({
                "temperature": item[0],
                "humidity": item[1],
                "pressure": item[2],
                "collect_time": item[3]
            })
        return result
    except Exception as e:
        print(f"查询传感器数据失败: {e}")
        return []

def get_alarm_logs(unhandled_only=True):
    """获取报警记录（默认只查未处理的）"""
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        if unhandled_only:
            cursor.execute('''
            SELECT id, alarm_type, alarm_value, alarm_time, is_handled
            FROM alarm_log 
            WHERE is_handled = 0
            ORDER BY alarm_time DESC
            ''')
        else:
            cursor.execute('''
            SELECT id, alarm_type, alarm_value, alarm_time, is_handled
            FROM alarm_log 
            ORDER BY alarm_time DESC
            ''')
        data = cursor.fetchall()
        conn.close()
        result = []
        for item in data:
            result.append({
                "id": item[0],
                "alarm_type": item[1],
                "alarm_value": item[2],
                "alarm_time": item[3],
                "is_handled": item[4]
            })
        return result
    except Exception as e:
        print(f"查询报警记录失败: {e}")
        return []

def mark_alarm_handled(alarm_id):
    """标记报警为已处理"""
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        cursor.execute('''
        UPDATE alarm_log 
        SET is_handled = 1 
        WHERE id = ?
        ''', (alarm_id,))
        conn.commit()
        conn.close()
        return True
    except Exception as e:
        print(f"标记报警已处理失败: {e}")
        return False

# 初始化数据库（首次运行时执行）
if __name__ == "__main__":
    init_database()