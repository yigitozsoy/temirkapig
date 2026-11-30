/* Devre simülatörü · Arduino / C++ mikrodenetleyici kod editörü ve yorumlayıcısı
   Sağ panelde kod yazma, sözdizimi denetimi, örnek skeçler, derleme ve canlı simülasyon.
   Arduino C++ fonksiyonları: pinMode, digitalWrite, digitalRead, analogWrite, analogRead,
   delay, millis, micros, Servo kütüphanesi, Serial.print/println.
*/
(function () {
  'use strict';
  const D = window.Devre = window.Devre || {};

  /* ---------------- Hazır Kod Şablonları (Örnekler) ---------------- */
  const CODE_EXAMPLES = {
    blink: {
      n: '1. Blink (LED Yanıp Sönme)',
      desc: 'D13 pinindeki dahili LED\'i 1 saniye aralıklarla yakıp söndürür.',
      code: `// Standart Arduino Blink
const int ledPin = 13;

void setup() {
  pinMode(ledPin, OUTPUT);
  Serial.begin(9600);
  Serial.println("Blink programı başlatıldı!");
}

void loop() {
  digitalWrite(ledPin, HIGH);
  Serial.println("LED AÇIK (HIGH)");
  delay(1000);
  
  digitalWrite(ledPin, LOW);
  Serial.println("LED KAPALI (LOW)");
  delay(1000);
}`
    },

    dc_pwm: {
      n: '2. DC Motor Hız & Yön Kontrolü (PWM)',
      desc: 'Pin 9 ve 10 üzerinden DC motor hızını PWM ile kademeli artırır ve yön değiştirir.',
      code: `// DC Motor Hız ve Yön Kontrolü (L298N veya Transistör)
const int motorPwm = 9;  // Hız (PWM)
const int motorDir = 10; // Yön (DIR)

void setup() {
  pinMode(motorPwm, OUTPUT);
  pinMode(motorDir, OUTPUT);
  Serial.begin(9600);
  Serial.println("DC Motor Kontrolcüsü Hazır.");
}

void loop() {
  // İleri yönde hızlanma
  digitalWrite(motorDir, LOW);
  Serial.println("İleri Yön: Hız artırılıyor...");
  for (int spd = 0; spd <= 255; spd += 25) {
    analogWrite(motorPwm, spd);
    delay(200);
  }
  delay(1000);

  // Motoru durdur
  analogWrite(motorPwm, 0);
  Serial.println("Motor Durduruldu.");
  delay(500);

  // Ters yönde çalıştırma
  digitalWrite(motorDir, HIGH);
  Serial.println("Geri Yön: Tam Hız");
  analogWrite(motorPwm, 200);
  delay(2000);

  analogWrite(motorPwm, 0);
  delay(1000);
}`
    },

    servo_sweep: {
      n: '3. Servo Motor Süpürme (0° - 180° Sweep)',
      desc: 'Pin 9\'a bağlı SG90 veya MG996R servo motoru 0 dereceden 180 dereceye tarar.',
      code: `// Servo Motor Sweep (0° - 180° Açı Tarama)
#include <Servo.h>

Servo myServo;
const int servoPin = 9;

void setup() {
  myServo.attach(servoPin);
  Serial.begin(9600);
  Serial.println("Servo Motor Süpürme Başlatıldı.");
}

void loop() {
  // 0 dereceden 180 dereceye
  for (int pos = 0; pos <= 180; pos += 10) {
    myServo.write(pos);
    Serial.print("Servo Açısı: ");
    Serial.println(pos);
    delay(100);
  }

  // 180 dereceden 0 dereceye geri dönüş
  for (int pos = 180; pos >= 0; pos -= 10) {
    myServo.write(pos);
    Serial.print("Servo Açısı: ");
    Serial.println(pos);
    delay(100);
  }
}`
    },

    stepper_28byj: {
      n: '4. 28BYJ-48 Step Motor Döndürme',
      desc: 'Pin 8, 9, 10, 11 üzerinden 4 fazlı 28BYJ-48 step motorunu tam adım sekansı ile döndürür.',
      code: `// 28BYJ-48 5V Unipolar Step Motor Sürücüsü
const int pin1 = 8;
const int pin2 = 9;
const int pin3 = 10;
const int pin4 = 11;

// 4 adımlı tam adım dizilimi
const int stepMatrix[4][4] = {
  {1, 0, 0, 0},
  {0, 1, 0, 0},
  {0, 0, 1, 0},
  {0, 0, 0, 1}
};

void setup() {
  pinMode(pin1, OUTPUT);
  pinMode(pin2, OUTPUT);
  pinMode(pin3, OUTPUT);
  pinMode(pin4, OUTPUT);
  Serial.begin(9600);
  Serial.println("Step Motor Başlatıldı: Saat yönünde dönüyor...");
}

void loop() {
  for (int step = 0; step < 4; step++) {
    digitalWrite(pin1, stepMatrix[step][0]);
    digitalWrite(pin2, stepMatrix[step][1]);
    digitalWrite(pin3, stepMatrix[step][2]);
    digitalWrite(pin4, stepMatrix[step][3]);
    delay(20); // Adım hızı (ms)
  }
}`
    },

    nema_a4988: {
      n: '5. NEMA 17 Step Motor (A4988 Sürücü)',
      desc: 'A4988 sürücüsünün STEP (Pin 3) ve DIR (Pin 2) pinlerine darbe göndererek NEMA 17 motoru sürer.',
      code: `// NEMA 17 Bipolar Step Motor + A4988 Sürücü
const int dirPin = 2;
const int stepPin = 3;

void setup() {
  pinMode(stepPin, OUTPUT);
  pinMode(dirPin, OUTPUT);
  Serial.begin(9600);
  Serial.println("NEMA 17 + A4988 Sürücü Hazır.");
}

void loop() {
  // Saat Yönünde 200 Adım (1 Tam Tur)
  digitalWrite(dirPin, HIGH);
  Serial.println("Saat Yönü (CW) 1 Tam Tur Dönüyor...");
  for (int i = 0; i < 200; i++) {
    digitalWrite(stepPin, HIGH);
    delay(5);
    digitalWrite(stepPin, LOW);
    delay(5);
  }
  delay(1000);

  // Saat Yönünün Tersine (CCW) 200 Adım
  digitalWrite(dirPin, LOW);
  Serial.println("Ters Yön (CCW) 1 Tam Tur Dönüyor...");
  for (int i = 0; i < 200; i++) {
    digitalWrite(stepPin, HIGH);
    delay(5);
    digitalWrite(stepPin, LOW);
    delay(5);
  }
  delay(1000);
}`
    },

    bldc_esc: {
      n: '6. BLDC Drone Motoru ESC Kontrolü',
      desc: 'Pin 9 üzerinden fırçasız (BLDC) motor ESC\'sine 1000-2000 µs servo sinyali gönderir.',
      code: `// BLDC Drone Motoru & ESC Gaz Kontrolü
#include <Servo.h>

Servo esc;
const int escPin = 9;

void setup() {
  esc.attach(escPin);
  Serial.begin(9600);
  Serial.println("ESC Kalibrasyonu & Başlatma...");
  
  // %0 Gaz (1000 us arming sinyali)
  esc.write(0);
  delay(2000);
  Serial.println("Motor Hazır!");
}

void loop() {
  // %20 Gaz (Düşük devir)
  Serial.println("Gaz: %20 (Kalkış Hazırlığı)");
  esc.write(36); // 180 * 0.20
  delay(3000);

  // %50 Gaz (Seyir İtkisi)
  Serial.println("Gaz: %50 (Seyir İtkisi)");
  esc.write(90); // 180 * 0.50
  delay(3000);

  // %80 Gaz (Hızlı Tırmanış)
  Serial.println("Gaz: %80 (Yüksek Güç)");
  esc.write(144);
  delay(2000);

  // Rölanti
  esc.write(0);
  Serial.println("Motor Rölantiye Alındı.");
  delay(3000);
}`
    },

    pot_motor: {
      n: '7. Potansiyometre ile Motor Hızı (ADC → PWM)',
      desc: 'A0 pinindeki potansiyometre gerilimini okuyup Pin 9\'daki motor hızını orantılı ayarlar.',
      code: `// Potansiyometre ile Hassas Motor Hız Kontrolü
const int potPin = A0;
const int motorPin = 9;

void setup() {
  pinMode(motorPin, OUTPUT);
  Serial.begin(9600);
  Serial.println("Analog Hız Kontrolcüsü Devrede.");
}

void loop() {
  int sensorValue = analogRead(potPin); // 0 - 1023
  int motorSpeed = map(sensorValue, 0, 1023, 0, 255); // 0 - 255 PWM

  analogWrite(motorPin, motorSpeed);

  Serial.print("Potansiyometre: ");
  Serial.print(sensorValue);
  Serial.print(" -> Motor PWM: ");
  Serial.println(motorSpeed);

  delay(250);
}`
    },

    button_motor: {
      n: '8. Buton ile Motor Aç / Kapa (Toggle)',
      desc: 'Pin 2\'deki butona basıldığında Pin 9\'daki motoru açar, tekrar basıldığında kapatır.',
      code: `// Buton ile Motor Toggle (Aç/Kapa)
const int buttonPin = 2;
const int motorPin = 9;

int motorState = 0;
int lastButtonState = HIGH;

void setup() {
  pinMode(buttonPin, INPUT_PULLUP);
  pinMode(motorPin, OUTPUT);
  Serial.begin(9600);
  Serial.println("Buton Kontrollü Motor Sistemi.");
}

void loop() {
  int buttonState = digitalRead(buttonPin);

  // Butona basılma kenarı (HIGH -> LOW)
  if (buttonState == LOW && lastButtonState == HIGH) {
    motorState = !motorState;
    digitalWrite(motorPin, motorState ? HIGH : LOW);
    
    Serial.print("Motor Durumu: ");
    Serial.println(motorState ? "ÇALIŞIYOR" : "DURDURULDU");
    delay(200); // Buton ark önleme (debounce)
  }

  lastButtonState = buttonState;
  delay(20);
}`
    },

    esp32_hx711_servo: {
      n: '9. ESP32-S3 + HX711 Tartı & Servo Kontrol',
      desc: '330 Ω Wheatstone köprüsünden gerinim verisini okur, INA219 akımını izler ve servoyu konumlandırır.',
      code: `// ESP32-S3 Endüstriyel Tartı, Akım İzleme ve Servo Sistemi
// - Güç: 220V AC -> 12V DC -> Çift L7805 (5V)
// - Koruma: 2A Cam Sigorta + INA219 Şönt
// - Sensör: HX711 330 Ohm Wheatstone Yarım Köprü (2 Direnç + 2 Strain Gauge)
#include <Servo.h>

const int hxDtPin = 4;
const int hxSckPin = 5;
const int servoPin = 18;

Servo myServo;

void setup() {
  pinMode(hxSckPin, OUTPUT);
  pinMode(hxDtPin, INPUT);
  myServo.attach(servoPin);
  
  Serial.begin(9600);
  Serial.println("================================================");
  Serial.println("ESP32-S3 Akıllı Tartı & Servo Sistemi Devrede");
  Serial.println("Besleme: 220V AC -> 12V DC -> Çift L7805 (5V)");
  Serial.println("Koruma: 2A Cam Sigorta + INA219 Akım Sensörü");
  Serial.println("Sensör: HX711 + 330 Ohm Wheatstone Yarım Köprü");
  Serial.println("================================================");
}

void loop() {
  // 1. HX711 / Strain Gauge analog okuma
  int rawStrain = analogRead(hxDtPin);
  
  // 2. Gerinime göre servoyu 0° - 180° arasına konumlandır
  int servoAngle = map(rawStrain, 0, 1023, 0, 180);
  servoAngle = constrain(servoAngle, 0, 180);
  myServo.write(servoAngle);

  // 3. Seri monitör canlı telemetri çıktısı
  Serial.print("[ESP32-S3] Gerinim: ");
  Serial.print(rawStrain);
  Serial.print(" | Servo Açısı: ");
  Serial.print(servoAngle);
  Serial.println("° | Hat: 5.0V (OK) | Sigorta: 2A (Sağlam)");

  delay(500);
}`
    }
  };

  /* ---------------- Arduino Kod Yorumlayıcı Motoru ---------------- */
  class ArduinoInterpreter {
    constructor(editor) {
      this.editor = editor;
      this.boardPart = null;
      this.running = false;
      this.code = '';
      this.serialLogs = [];
      this.simTime = 0;
      this.delayUntil = 0;
      this.setupExecuted = false;
      this.error = null;
      this.compiledFn = null;
    }

    setBoard(part) {
      this.boardPart = part;
    }

    loadCode(code) {
      this.code = code;
    }

    verify(code) {
      return this.compile(code !== undefined ? code : this.code);
    }

    compile(code) {
      this.code = code;
      this.error = null;

      try {
        const jsCode = this.transpileToJS(code);
        const factory = new Function('env', jsCode);
        this.compiledFn = factory;
        return { ok: true, msg: 'Derleme başarılı! Program hafızası hazır.' };
      } catch (err) {
        this.error = err.message;
        return { ok: false, msg: 'Sözdizimi hatası: ' + err.message };
      }
    }

    run(code) {
      return this.start(code !== undefined ? code : this.code);
    }

    reset() {
      this.stop();
    }

    start(code) {
      const c = code !== undefined ? code : this.code;
      const res = this.compile(c);
      if (!res.ok) return res;

      this.running = true;
      this.setupExecuted = false;
      this.simTime = 0;
      this.delayUntil = 0;
      this.serialLogs = [];

      if (this.boardPart) {
        this.boardPart._codeState = {
          active: true,
          pins: {}
        };
      }

      const env = this.createEnvironment();
      try {
        this.program = this.compiledFn(env);
        return { ok: true, msg: 'Program mikrodenetleyiciye yüklendi ve çalışıyor.' };
      } catch (err) {
        this.running = false;
        this.error = err.message;
        return { ok: false, msg: 'Çalıştırma hatası: ' + err.message };
      }
    }

    stop() {
      this.running = false;
      this.setupExecuted = false;
      if (this.boardPart && this.boardPart._codeState) {
        this.boardPart._codeState.active = false;
        this.boardPart._codeState.pins = {};
      }
    }

    step(simTime, dt) {
      if (!this.running || !this.program || !this.boardPart) return;
      this.simTime = simTime;

      if (simTime < this.delayUntil) return;

      try {
        if (!this.setupExecuted) {
          if (typeof this.program.setup === 'function') {
            this.program.setup();
          }
          this.setupExecuted = true;
          return;
        }

        if (typeof this.program.loop === 'function') {
          this.program.loop();
          if (this._serialBuffer) {
            this.log(this._serialBuffer);
            this._serialBuffer = '';
          }
        }
      } catch (err) {
        this.running = false;
        this.error = err.message;
        this.log('YÜRÜTME HATASI: ' + err.message);
      }
    }

    log(text) {
      const timeStr = `[${(this.simTime || 0).toFixed(2)}s] `;
      this.serialLogs.push(timeStr + text);
      if (this.serialLogs.length > 300) this.serialLogs.shift();
      if (this.onSerialOutput) this.onSerialOutput(text);
    }

    createEnvironment() {
      const self = this;
      const getP = () => self.boardPart;

      const normPin = (p) => {
        if (typeof p === 'number') {
          return p >= 14 && p <= 19 ? 'A' + (p - 14) : 'D' + p;
        }
        let s = String(p).trim().toUpperCase();
        if (/^\d+$/.test(s)) {
          const n = parseInt(s, 10);
          return n >= 14 && n <= 19 ? 'A' + (n - 14) : 'D' + n;
        }
        return s;
      };

      const ensurePinState = (p) => {
        const bp = getP();
        if (!bp) return null;
        if (!bp._codeState) bp._codeState = { active: true, pins: {} };
        const pn = normPin(p);
        if (!bp._codeState.pins[pn]) {
          bp._codeState.pins[pn] = { mode: 'OUTPUT', val: 0, pwm: null, servo: null };
        }
        return bp._codeState.pins[pn];
      };

      class VirtualServo {
        constructor() { this.pin = null; }
        attach(p) {
          this.pin = normPin(p);
          const ps = ensurePinState(this.pin);
          if (ps) { ps.mode = 'OUTPUT'; ps.servo = 90; }
        }
        write(angle) {
          if (!this.pin) return;
          const a = Math.max(0, Math.min(180, Number(angle) || 0));
          const ps = ensurePinState(this.pin);
          if (ps) {
            ps.mode = 'OUTPUT';
            ps.servo = a;
            ps.pwm = null;
          }
        }
        read() {
          const ps = ensurePinState(this.pin);
          return ps ? (ps.servo || 0) : 0;
        }
      }

      return {
        HIGH: 1, LOW: 0,
        OUTPUT: 'OUTPUT', INPUT: 'INPUT', INPUT_PULLUP: 'INPUT_PULLUP',
        A0: 'A0', A1: 'A1', A2: 'A2', A3: 'A3', A4: 'A4', A5: 'A5', A6: 'A6', A7: 'A7',

        pinMode: (pin, mode) => {
          const ps = ensurePinState(pin);
          if (ps) ps.mode = mode;
        },

        digitalWrite: (pin, val) => {
          const ps = ensurePinState(pin);
          if (ps) {
            ps.mode = 'OUTPUT';
            ps.val = val ? 1 : 0;
            ps.pwm = null;
            ps.servo = null;
          }
        },

        digitalRead: (pin) => {
          const bp = getP();
          if (!bp || !bp.st) return 0;
          const pn = normPin(pin);
          return (bp.st.din && bp.st.din[pn]) ? 1 : 0;
        },

        analogWrite: (pin, val) => {
          const ps = ensurePinState(pin);
          if (ps) {
            ps.mode = 'OUTPUT';
            ps.pwm = Math.max(0, Math.min(255, Number(val) || 0));
            ps.servo = null;
          }
        },

        analogRead: (pin) => {
          const bp = getP();
          if (!bp || !bp.st) return 0;
          const pn = normPin(pin);
          return bp.st.adc && bp.st.adc[pn] != null ? Math.round(bp.st.adc[pn]) : 0;
        },

        delay: (ms) => {
          const sec = (Number(ms) || 0) / 1000;
          self.delayUntil = self.simTime + sec;
        },

        delayMicroseconds: (us) => {
          const sec = (Number(us) || 0) / 1000000;
          self.delayUntil = self.simTime + sec;
        },

        millis: () => Math.floor(self.simTime * 1000),
        micros: () => Math.floor(self.simTime * 1000000),

        map: (x, in_min, in_max, out_min, out_max) => {
          return (x - in_min) * (out_max - out_min) / (in_max - in_min) + out_min;
        },

        constrain: (amt, low, high) => Math.max(low, Math.min(high, amt)),

        Serial: {
          begin: (baud) => { self.log(`Serial iletişim başlatıldı (${baud || 9600} baud)`); },
          print: (msg) => {
            self._serialBuffer = (self._serialBuffer || '') + String(msg != null ? msg : '');
          },
          println: (msg) => {
            const out = (self._serialBuffer || '') + String(msg != null ? msg : '');
            self._serialBuffer = '';
            self.log(out);
          }
        },

        Servo: VirtualServo
      };
    }

    transpileToJS(cpp) {
      let code = cpp;

      // 1. #include ve #define yönergeleri
      code = code.replace(/#include\s*<[^>]+>/g, '// include');
      code = code.replace(/#define\s+([A-Za-z0-9_]+)\s+([^\r\n]+)/g, 'const $1 = $2;');

      // 2. const değişken tanımları: const int x = 5; -> const x = 5;
      code = code.replace(/\bconst\s+(unsigned\s+)?(int|long|short|char|byte|float|double|boolean|bool|String|auto)\s+([A-Za-z0-9_]+)/g, 'const $3');

      // 3. Tip tanımlı değişkenler: int x = 5; -> let x = 5;
      code = code.replace(/\b(unsigned\s+)?(int|long|short|char|byte|float|double|boolean|bool|String|auto)\s+([A-Za-z0-9_]+)/g, 'let $3');

      // 4. Dizi tanımları: let arr[4] = {1, 2, 3, 4}; -> let arr = [1, 2, 3, 4];
      code = code.replace(/(const|let)\s+([A-Za-z0-9_]+)\s*(\[[^\]]*\])+\s*=\s*\{/g, '$1 $2 = [');
      code = code.replace(/\}\s*;/g, '];');
      code = code.replace(/\{\s*([0-9\s,\.-]+)\s*\}/g, '[$1]'); // iç 2D dizi satırları

      // 5. Servo nesnesi: Servo myServo; -> let myServo = new Servo();
      code = code.replace(/\bServo\s+([A-Za-z0-9_]+)\s*;/g, 'let $1 = new Servo();');

      // 6. C++ fonksiyon tanımları:
      // void setup() -> function setup()
      // void loop() -> function loop()
      // void / int / float fonksiyonAdı(parametreler) -> function fonksiyonAdı(...)
      code = code.replace(/\b(void|int|float|double|bool|long|byte|String)\s+([A-Za-z0-9_]+)\s*\(([^)]*)\)\s*\{/g, (match, retType, fnName, params) => {
        // parametrelerdeki tipleri kaldır: (int a, float b) -> (a, b)
        const cleanParams = params.replace(/\b(const\s+)?(unsigned\s+)?(int|long|short|char|byte|float|double|boolean|bool|String|auto)\s*(&|\*)?\s*/g, '');
        return `function ${fnName}(${cleanParams}) {`;
      });

      const apiHeader = `
        const {
          HIGH, LOW, OUTPUT, INPUT, INPUT_PULLUP,
          A0, A1, A2, A3, A4, A5, A6, A7,
          pinMode, digitalWrite, digitalRead, analogWrite, analogRead,
          delay, delayMicroseconds, millis, micros, map, constrain,
          Serial, Servo
        } = env;
      `;

      return `
        ${apiHeader}
        ${code}
        return {
          setup: typeof setup === 'function' ? setup : () => {},
          loop: typeof loop === 'function' ? loop : () => {}
        };
      `;
    }
  }

  D.CODE_EXAMPLES = CODE_EXAMPLES;
  D.ArduinoInterpreter = ArduinoInterpreter;

})();
