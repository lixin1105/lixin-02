import Adafruit_DHT
import smbus2
import bmp085
import time
from config import DHT11_PIN, BMP085_I2C_BUS

# 初始化传感器
DHT_SENSOR = Adafruit_DHT.DHT11
bus = smbus2.SMBus(BMP085_I2C_BUS)
bmp_sensor = bmp085.BMP085(bus)

def read_sensor_data():
    """读取温湿度和气压数据"""
    try:
        # 读取DHT11
        humidity, temperature = Adafruit_DHT.read(DHT_SENSOR, DHT11_PIN)
        # 读取BMP085
        pressure = bmp_sensor.get_pressure() / 100  # 转换为hPa
        
        if humidity is None or temperature is None:
            return None
        
        return {
            "temperature": round(temperature, 1),
            "humidity": round(humidity, 1),
            "pressure": round(pressure, 1)
        }
    except Exception as e:
        print(f"传感器读取失败: {e}")
        return None

# 测试代码
if __name__ == "__main__":
    while True:
        data = read_sensor_data()
        if data:
            print(f"温度: {data['temperature']}°C, 湿度: {data['humidity']}%, 气压: {data['pressure']}hPa")
        time.sleep(2)