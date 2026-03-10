import sys
import time
import cv2
import torch
import RPi.GPIO as GPIO
from PyQt5.QtWidgets import (QApplication, QWidget, QLabel, QPushButton, 
                             QVBoxLayout, QHBoxLayout, QFrame, QGridLayout)
from PyQt5.QtCore import QThread, pyqtSignal, Qt
from PyQt5.QtGui import QPixmap, QImage

# 导入项目模块
from config import (DHT11_PIN, MOTOR_IN1, MOTOR_IN2, RELAY_PIN,
                    INSECT_CLASSES, CONFIDENCE_THRESHOLD,
                    CAMERA_WIDTH, CAMERA_HEIGHT)
from sensor_utils import read_sensor_data

# ---------------------- 后台线程 ----------------------
class SensorThread(QThread):
    """传感器数据采集线程"""
    sensor_signal = pyqtSignal(dict)
    
    def run(self):
        while True:
            data = read_sensor_data()
            if data:
                self.sensor_signal.emit(data)
            time.sleep(2)

class InsectThread(QThread):
    """昆虫识别线程"""
    insect_signal = pyqtSignal(dict)
    
    def __init__(self):
        super().__init__()
        self.model = torch.hub.load('ultralytics/yolov5', 'yolov5s', pretrained=True)
        self.cap = cv2.VideoCapture(0)
        self.cap.set(3, CAMERA_WIDTH)
        self.cap.set(4, CAMERA_HEIGHT)
    
    def run(self):
        while True:
            ret, frame = self.cap.read()
            if ret:
                # YOLOv5推理
                results = self.model(frame)
                detections = []
                for *box, conf, cls in results.xyxy[0]:
                    class_name = self.model.names[int(cls)]
                    if class_name in INSECT_CLASSES and conf > CONFIDENCE_THRESHOLD:
                        detections.append(class_name)
                
                # 转换帧为QPixmap
                rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                h, w, ch = rgb_frame.shape
                bytes_per_line = ch * w
                qt_frame = QImage(rgb_frame.data, w, h, bytes_per_line, QImage.Format_RGB888)
                pixmap = QPixmap.fromImage(qt_frame).scaled(480, 320, Qt.KeepAspectRatio)
                
                self.insect_signal.emit({
                    "detections": detections,
                    "frame": pixmap
                })
            time.sleep(0.5)
    
    def stop(self):
        self.cap.release()
        cv2.destroyAllWindows()

# ---------------------- 主界面 ----------------------
class AgriTouchUI(QWidget):
    def __init__(self):
        super().__init__()
        self.motor_status = False
        self.init_gpio()
        self.init_ui()
        self.init_threads()
    
    def init_gpio(self):
        """初始化GPIO"""
        GPIO.setmode(GPIO.BCM)
        GPIO.setwarnings(False)
        GPIO.setup([MOTOR_IN1, MOTOR_IN2, RELAY_PIN], GPIO.OUT)
        GPIO.output([MOTOR_IN1, MOTOR_IN2, RELAY_PIN], GPIO.LOW)
    
    def init_ui(self):
        """初始化界面"""
        self.setWindowTitle('智慧农业监测系统')
        self.setGeometry(0, 0, 800, 480)  # 适配7寸触摸屏
        self.setStyleSheet("""
            QWidget { font-size: 16px; }
            QFrame { border: 1px solid #ccc; border-radius: 8px; padding: 10px; margin: 5px; }
            QPushButton { padding: 10px 20px; font-size: 18px; border-radius: 8px; background: #4CAF50; color: white; }
            QPushButton:pressed { background: #45a049; }
            QLabel { padding: 5px; }
        """)
        
        # 主布局
        main_layout = QVBoxLayout()
        
        # 1. 环境数据区域
        sensor_frame = QFrame()
        sensor_layout = QGridLayout()
        self.temp_label = QLabel('温度: -- °C')
        self.humid_label = QLabel('湿度: -- %')
        self.press_label = QLabel('气压: -- hPa')
        sensor_layout.addWidget(self.temp_label, 0, 0)
        sensor_layout.addWidget(self.humid_label, 0, 1)
        sensor_layout.addWidget(self.press_label, 0, 2)
        sensor_frame.setLayout(sensor_layout)
        main_layout.addWidget(sensor_frame)
        
        # 2. 昆虫识别区域
        insect_frame = QFrame()
        insect_layout = QVBoxLayout()
        self.insect_label = QLabel('昆虫识别: 暂无数据')
        self.camera_label = QLabel()
        self.camera_label.setAlignment(Qt.AlignCenter)
        insect_layout.addWidget(self.insect_label)
        insect_layout.addWidget(self.camera_label)
        insect_frame.setLayout(insect_layout)
        main_layout.addWidget(insect_frame)
        
        # 3. 电机控制区域
        motor_frame = QFrame()
        motor_layout = QHBoxLayout()
        self.motor_btn = QPushButton('开启电机')
        self.motor_btn.clicked.connect(self.toggle_motor)
        self.motor_status_label = QLabel('电机状态: 关闭')
        motor_layout.addWidget(self.motor_btn)
        motor_layout.addWidget(self.motor_status_label)
        motor_frame.setLayout(motor_layout)
        main_layout.addWidget(motor_frame)
        
        self.setLayout(main_layout)
    
    def init_threads(self):
        """启动后台线程"""
        # 传感器线程
        self.sensor_thread = SensorThread()
        self.sensor_thread.sensor_signal.connect(self.update_sensor)
        self.sensor_thread.start()
        
        # 昆虫识别线程
        self.insect_thread = InsectThread()
        self.insect_thread.insect_signal.connect(self.update_insect)
        self.insect_thread.start()
    
    def update_sensor(self, data):
        """更新传感器数据显示"""
        self.temp_label.setText(f"温度: {data['temperature']} °C")
        self.humid_label.setText(f"湿度: {data['humidity']} %")
        self.press_label.setText(f"气压: {data['pressure']} hPa")
    
    def update_insect(self, data):
        """更新昆虫识别显示"""
        if data['detections']:
            self.insect_label.setText(f"昆虫识别: {', '.join(data['detections'])}")
        else:
            self.insect_label.setText("昆虫识别: 未识别到昆虫")
        self.camera_label.setPixmap(data['frame'])
    
    def toggle_motor(self):
        """切换电机状态"""
        self.motor_status = not self.motor_status
        if self.motor_status:
            GPIO.output(RELAY_PIN, GPIO.HIGH)
            GPIO.output(MOTOR_IN1, GPIO.HIGH)
            GPIO.output(MOTOR_IN2, GPIO.LOW)
            self.motor_btn.setText('关闭电机')
            self.motor_status_label.setText('电机状态: 开启')
        else:
            GPIO.output([MOTOR_IN1, MOTOR_IN2], GPIO.LOW)
            GPIO.output(RELAY_PIN, GPIO.LOW)
            self.motor_btn.setText('开启电机')
            self.motor_status_label.setText('电机状态: 关闭')
    
    def closeEvent(self, event):
        """窗口关闭时清理资源"""
        self.insect_thread.stop()
        GPIO.cleanup()
        event.accept()

# ---------------------- 启动程序 ----------------------
if __name__ == '__main__':
    app = QApplication(sys.argv)
    ui = AgriTouchUI()
    ui.showFullScreen()  # 全屏显示（适配触摸屏）
    sys.exit(app.exec_())