#include "esp_camera.h"
#include "SPIFFS.h"
#include <WiFi.h>
#include <WebServer.h>
#include "HTTPClient.h"
#include "base64.h"
#include "time.h"

// Pin definition for CAMERA_MODEL_AI_THINKER
#define PWDN_GPIO_NUM     32
#define RESET_GPIO_NUM    -1
#define XCLK_GPIO_NUM      0
#define SIOD_GPIO_NUM     26
#define SIOC_GPIO_NUM     27
#define Y9_GPIO_NUM       35
#define Y8_GPIO_NUM       34
#define Y7_GPIO_NUM       39
#define Y6_GPIO_NUM       36
#define Y5_GPIO_NUM       21
#define Y4_GPIO_NUM       19
#define Y3_GPIO_NUM       18
#define Y2_GPIO_NUM        5
#define VSYNC_GPIO_NUM    25
#define HREF_GPIO_NUM     23
#define PCLK_GPIO_NUM     22

// Wi-Fi credentials
const char* ssid = "onlime112";
const char* password = "28092004";

// Time config
struct tm timeinfo;
struct tm timeinfo_cur;

const char* ntpServer = "pool.ntp.org";
const long gmtOffset_sec = 3 * 3600; 
const int daylightOffset_sec = 0;

const int targetHour = -1;
const int targetMinute = 1;
static bool alreadyTaken = false;

WebServer server(80);
camera_config_t config;

void configInitCamera(){
  config.ledc_channel = LEDC_CHANNEL_0;
  config.ledc_timer = LEDC_TIMER_0;
  config.pin_d0 = Y2_GPIO_NUM;
  config.pin_d1 = Y3_GPIO_NUM;
  config.pin_d2 = Y4_GPIO_NUM;
  config.pin_d3 = Y5_GPIO_NUM;
  config.pin_d4 = Y6_GPIO_NUM;
  config.pin_d5 = Y7_GPIO_NUM;
  config.pin_d6 = Y8_GPIO_NUM;
  config.pin_d7 = Y9_GPIO_NUM;
  config.pin_xclk = XCLK_GPIO_NUM;
  config.pin_pclk = PCLK_GPIO_NUM;
  config.pin_vsync = VSYNC_GPIO_NUM;
  config.pin_href = HREF_GPIO_NUM;
  config.pin_sscb_sda = SIOD_GPIO_NUM;
  config.pin_sscb_scl = SIOC_GPIO_NUM;
  config.pin_pwdn = PWDN_GPIO_NUM;
  config.pin_reset = RESET_GPIO_NUM;
  config.xclk_freq_hz = 20000000;
  config.pixel_format = PIXFORMAT_JPEG;
  config.grab_mode = CAMERA_GRAB_LATEST;

  if(psramFound()){
    config.frame_size = FRAMESIZE_SVGA; // Уменьшим размер для надежности
    config.jpeg_quality = 12;
    config.fb_count = 2;
  } else {
    config.frame_size = FRAMESIZE_VGA;
    config.jpeg_quality = 12;
    config.fb_count = 1;
  }
  
  esp_err_t err = esp_camera_init(&config);
  if (err != ESP_OK) {
    Serial.printf("Camera init failed with error 0x%x", err);
    ESP.restart();
  }
}

// Connect to WiFi
void initWiFi(){
  WiFi.begin(ssid, password);
  Serial.print("Connecting to WiFi");
  int attempts = 0;
  while (WiFi.status() != WL_CONNECTED && attempts < 20) {
    delay(500);
    Serial.print(".");
    attempts++;
  }
  
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("\nFailed to connect to WiFi");
    ESP.restart();
  }
  
  Serial.println("\nConnected to WiFi");
  Serial.print("IP Address: ");
  Serial.println(WiFi.localIP());
}

bool sendPhotoToServer() {
  // Проверяем подключение к WiFi
  if (WiFi.status() != WL_CONNECTED) {
    Serial.println("WiFi not connected");
    return false;
  }

  // Получаем кадр с камеры
  camera_fb_t *fb = esp_camera_fb_get();
  if (!fb) {
    Serial.println("Camera capture failed");
    return false;
  }

  // Serial.printf("Captured image size: %d bytes\n", fb->len);

  HTTPClient http;
  bool success = false;
  
  try {
    // Начинаем HTTP соединение
    http.begin("http://192.168.1.34:5000/upload");
    http.addHeader("Content-Type", "image/jpeg");

    // (!Новое!)Добавляем оригинальное имя файла, если оно указано
    if (filename != nullptr && strlen(filename) > 0) {
      http.addHeader("X-Original-Filename", filename);
    } else {
      // Создаем имя файла на основе времени
      char defaultFilename[64];
      snprintf(defaultFilename, sizeof(defaultFilename), "IMG_%lu.jpg", millis());
      http.addHeader("X-Original-Filename", defaultFilename);
    }
    
    // Устанавливаем таймауты
    http.setTimeout(10000);
    http.setConnectTimeout(5000);
    
    // Serial.println("Sending photo to server...");
    
    // Отправляем данные
    int httpResponseCode = http.POST(fb->buf, fb->len);
    
    if (httpResponseCode > 0) {
      // Serial.printf("Photo sent successfully. Response code: %d\n", httpResponseCode);
      // Serial.printf("Server response: %s\n", http.getString().c_str());
      success = true;
    } else {
      Serial.printf("Error sending photo: %s\n", http.errorToString(httpResponseCode).c_str());
      Serial.printf("Error code: %d\n", httpResponseCode);
    }
  }
  catch (...) {
    Serial.println("Exception during HTTP request");
  }
  
  // Всегда очищаем ресурсы
  http.end();
  esp_camera_fb_return(fb);
  
  return success;
}

void takeAndSendPhoto() {
  //Serial.println("Attempting to take and send photo...");
  
  for (int attempt = 1; attempt <= 3; attempt++) {
    // Serial.printf("Attempt %d...\n", attempt);
    
    if (sendPhotoToServer()) {
      // Serial.println("Photo sent successfully!");
      return;
    }
    
    delay(2000); // Ждем перед повторной попыткой
  }
  
  // Serial.println("Failed to send photo after 3 attempts");
}

void displayTime(int h, int m, int s){
    Serial.print(h);
    Serial.print(":");
    Serial.print(m);
    Serial.print(":");
    Serial.println(s);
    Serial.println("-----------");
}

void setup() {
  Serial.begin(115200);
  delay(2000);

  Serial.println("Initializing camera...");
  configInitCamera();
  Serial.println("Camera OK");

  Serial.println("Connecting to WiFi...");
  initWiFi();
  Serial.println("WiFi OK");

  // Переделать
  Serial.println("Synchronizing Time");
  configTime(gmtOffset_sec, daylightOffset_sec, ntpServer);

  // while (!getLocalTime(&timeinfo)){
  //   Serial.println("Trying to synchronize time...");
  //   delay(1000);
  // }

  // Даем время для стабилизации
  delay(1000);
    
}

void loop() {

  while (!getLocalTime(&timeinfo)){
    Serial.println("Failed to sync time, trying again");
    delay(1000);
  }

  // Переделать
  // if (timeinfo.tm_min % targetMinute == 0 && !alreadyTaken){
  if (timeinfo.tm_min % targetMinute == 0){
    getLocalTime(&timeinfo_cur);
    Serial.println("Time before taking photo");
    displayTime(timeinfo_cur.tm_hour, timeinfo_cur.tm_min, timeinfo_cur.tm_sec);

    takeAndSendPhoto();
    alreadyTaken = true;

    getLocalTime(&timeinfo_cur);
    Serial.println("Time after taking photo");
    displayTime(timeinfo_cur.tm_hour, timeinfo_cur.tm_min, timeinfo_cur.tm_sec);
    
  } else if (timeinfo.tm_min % targetMinute != 0){
    alreadyTaken = false;

    getLocalTime(&timeinfo_cur);
    Serial.println("skip iteration, wrong timing");
    displayTime(timeinfo_cur.tm_hour, timeinfo_cur.tm_min, timeinfo_cur.tm_sec);
  }
  else{
    getLocalTime(&timeinfo_cur);
    Serial.println("skip iteration, photo already taken");
    displayTime(timeinfo_cur.tm_hour, timeinfo_cur.tm_min, timeinfo_cur.tm_sec);
  }

  Serial.println("+++++++++++++++");
  Serial.println();

  delay(3000); // Для поддержки потребления энергии, чтобы павербанк не отключился
  esp_sleep_enable_timer_wakeup(20 * 1000000);
  esp_light_sleep_start();

}