# 硬件引脚配置
DHT11_PIN = 17          # DHT11数据引脚
BMP085_I2C_BUS = 1      # BMP085 I2C总线
MOTOR_IN1 = 18          # L298N IN1
MOTOR_IN2 = 23          # L298N IN2
RELAY_PIN = 27          # 继电器引脚

# 自动控制阈值
TEMP_THRESHOLD_ON = 30   # 温度超过30℃开启电机
TEMP_THRESHOLD_OFF = 25  # 温度低于25℃关闭电机

# 报警阈值（新增）
ALARM_TEMP_HIGH = 35     # 温度过高报警阈值
ALARM_TEMP_LOW = 10      # 温度过低报警阈值
ALARM_HUMID_HIGH = 85    # 湿度过高报警阈值
ALARM_HUMID_LOW = 20     # 湿度过低报警阈值
ALARM_PRESSURE_HIGH = 1050  # 气压过高报警阈值
ALARM_PRESSURE_LOW = 950   # 气压过低报警阈值

# 昆虫识别配置
INSECT_CLASSES = ['bee', 'butterfly', 'ant', 'fly', 'grasshopper']
CONFIDENCE_THRESHOLD = 0.5  # 识别置信度阈值
CAMERA_WIDTH = 640
CAMERA_HEIGHT = 480

# Web服务配置
WEB_HOST = '0.0.0.0'
WEB_PORT = 5000