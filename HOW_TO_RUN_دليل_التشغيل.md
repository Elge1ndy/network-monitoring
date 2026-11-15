# دليل التشغيل السريع الموحد للنظام
# NetFault NOC — Quick Start & Unified Control Center Guide

---

## ⚡ التشغيل بنقرة واحدة (One-Click Launch)

لأي شخص يتم إرسال هذا المشروع إليه على أي جهاز كمبيوتر يعمل بنظام Windows:

> **كل ما عليك فعله هو الضغط مرتين (Double Click) على الأداة الموحدة الشاملة:**
> 
> 🟢 **`START_SYSTEM.bat`**

---

### ماذا تقدم لك أداة `START_SYSTEM.bat` الموحدة؟

عند تشغيلها، تظهر لك لوحة التحكم الشاملة التالية:

```text
===============================================================================
           نظام رصد وتشخيص أعطال الشبكات الذكي (NetFault NOC Dashboard)
            Network Fault Detection & Management System — All-In-One Launcher
===============================================================================

  [1] 🚀 تشغيل كل شيء بنقرة واحدة (Start All Services & Open Everything)
  [2] 🛑 إيقاف جميع الخدمات بأمان (Stop All Services & Clean Ports)
  [3] 📟 فتح شاشات الكونسول التفاعلية للأجهزة (Open Device Consoles - PuTTY)
  [4] ⚙️ إعداد وترقية سويتش سيسكو المدار (Setup Cisco Managed Switch)
  [5] 🌐 فتح لوحة التحكم في المتصفح فقط (Open Web Dashboard)
  [6] 🔍 فحص حالة النظام والمنافذ الحية (System Health & Port Check)
  [0] خروج (Exit)

===============================================================================
  اضغط Enter مباشرة للتشغيل الكامل [1]، أو اكتب رقم الخيار:
```

* **إذا ضغطت `Enter` مباشرة:**
  سيتم تلقائياً اختيار **[1]** وتشغيل كل شيء فوراً:
  1. تشغيل ماكينة GNS3 VM وخادم GNS3 Server (Port 3080).
  2. نشر التوبولوجي وتشغيل جميع أجهزة الشبكة وربطها بقاعدة البيانات.
  3. فتح واجهة محاكي GNS3 المرئية على الشاشة.
  4. فتح المتصفح تلقائياً على لوحة التحكم: `http://127.0.0.1:8000`.
  5. تشغيل خادم FastAPI / Uvicorn المباشر.

* **الخيار [2] - إيقاف الخدمات:**
  يغلق جميع السيرفرات والأجهزة الافتراضية بأمان ويحرر المنافذ 8000 و 3080 بضغطة واحدة.

* **الخيار [3] - كونسول الأجهزة (PuTTY):**
  يفتح شاشات الكونسول التفاعلية لأي جهاز تختاره (PC1, PC3, PC4, R1, SW1, SW2) أو فتحها جميعاً دفعة واحدة بنقرة واحدة.

* **الخيار [4] - إعداد سويتش سيسكو:**
  لتفعيل سويتش سيسكو المدار تلقائياً فور وضع ملف الـ IOS في مجلد `images`.

* **الخيار [6] - فحص حالة النظام:**
  يفحص حالة المنافذ الحية ويوضح ما إذا كانت السيرفرات والماكينات الافتراضية تعمل أم لا.

---

## 🌐 تفاصيل شبكة الـ GNS3 وسيسكو المدمجة بالمشروع (100% Genuine Cisco IOS)

| الجهاز | النوع | المنفذ (Console Port) | عنوان الـ IP | الوظيفة وأوامر الـ CLI المدعومة |
| :--- | :--- | :--- | :--- | :--- |
| **R1** | **Cisco 3725 Enterprise Router** | **5001** | `192.168.10.1` | راوتر سيسكو الحقيقي: `en`, `conf t`, `int fa0/0`, `ip addr`, `shutdown`, `no shut`, `show ip int br`, `show ip route`, `show run`, `ping` |
| **SW1** | **Cisco Catalyst Managed Switch** | **5002** | `192.168.10.2` | سويتش مدار: `en`, `conf t`, `vlan 10`, `int fa1/1`, `switchport access vlan`, `shutdown`, `show vlan brief`, `show mac address-table`, `show run` |
| **SW2** | **Cisco Catalyst Managed Switch** | **5003** | `192.168.20.2` | سويتش توزيع الخوادم: إدارة الـ Trunk والـ Access وحالة المنافذ الحية |
| **PC1** | **VPCS Workstation** | **5004** | `192.168.10.19` | محطة عمل قسم IT: تقبل أوامر `ip`, `ping`, `show ip`, `trace` |
| **PC2** | **VPCS Workstation** | **5006** | `192.168.10.20` | محطة عمل موظفي المبيعات |
| **PC3** | **VPCS Workstation** | **5008** | `192.168.10.18` | محطة عمل إدارة الحسابات |
| **PC4** | **VPCS Workstation** | **5010** | `192.168.20.14` | محطة عمل الشبكة الفرعية الثانية (Subnet 2) |

---

## 🚀 الأقسام والميزات المتقدمة الجديدة في لوحة التحكم (NOC Dashboard)

عند فتح لوحة التحكم على الرابط `http://127.0.0.1:8000`، ستجد في القائمة الجانبية الأقسام المتقدمة التالية:

### 1. اكتشاف الشبكة (Network Discovery)
- **الوظيفة:** عمل مسح آلي فوري لكامل توبولوجي GNS3 واكتشاف الأجهزة والروابط الجديدة تلقائياً عبر بروتوكول CDP.
- **كيفية الاستخدام:** اضغط على زر **Run Discovery Now** لمزامنة الأجهزة ومنافذ التوصيل وسجل التغييرات.

### 2. النسخ الاحتياطي وانحراف الإعدادات (Config Backups & Drift Detection)
- **الوظيفة:** سحب ملفات الـ `running-config` الحقيقية من راوتر سيسكو وتوليد مقارنة بصرية سطر بسطر (Diff Viewer).
- **كيفية الاستخدام:**
  - اضغط **Take Backup** لأي جهاز لسحب نسخته الحالية وحفظها ببصمة SHA-256.
  - اضغط **Check Drift** لمقارنة الجهاز الحي مع نسخته المرجعية وتصنيف التغييرات (Interfaces, IPs, VLANs, Routing).
  - اضغط **Compare Any 2 Backups** لفتح نافذة المقارنة الملونة (+ أخضر للإضافات، - أحمر للمحذوفات).
  - اضغط **Restore** لاسترجاع أي إعداد سابق بأمان بعد تأكيد المشغل.

### 3. مركز التعافي التلقائي من الأعطال (Recovery Center)
- **الوظيفة:** تحليل الحوادث النشطة واقتراح أوامر علاجية معتمدة وتنفيذها بعد موافقة المسؤول.
- **كيفية الاستخدام:**
  - عند حدوث عطل (مثل `Interface Down` أو `Link Failure`)، يتم إنشاء توصية بحالة `pending_approval`.
  - راجع الأوامر المقترحة وسبب العطل والنتيجة المتوقعة.
  - اضغط **Approve & Execute** ليتم تنفيذ الأمر فوراً عبر الـ CLI، والتحقق التلقائي من عودة المنفذ لحالة UP، وإغلاق الحادث وتوثيقه في سجل التدقيق (Audit Log).

### 4. تحليل تأثير الأعطال والاعتماديات (Impact Analysis)
- **الوظيفة:** حساب نطاق العطل (Blast Radius) والتمييز بين الأجهزة المتعطلة مؤكداً والأجهزة المعزولة بسبب انقطاع مسار الاتصال.
- **كيفية الاستخدام:**
  - اضغط **Run Impact Analysis Now** لرسم شجرة الاعتماديات وحساب عدد الأجهزة المتأثرة والشبكات الفرعية المتضررة (Subnets) ومستوى الخطورة العام (Critical / High).

---

## 🧪 تشغيل حزمة الاختبارات الشاملة (14-Point Automated Verification Suite)

تم تضمين سكربت اختبار آلي شامل يتحقق من كافة الميزات المتقدمة مباشرة على أجهزة سيسكو الحقيقية و GNS3:

افتح موجه أوامر PowerShell في مجلد المشروع ونفذ:

```powershell
python scripts/verify_advanced_features.py
```

### نتيجة الاختبارات المعتمدة (14 / 14 - بنسبة 100%):
- [x] **Test 1:** Automatic GNS3 Node Discovery — **PASS**
- [x] **Test 2:** Topology Link & Interface Synchronization — **PASS**
- [x] **Test 3:** Actual Cisco Interface Configuration Change — **PASS**
- [x] **Test 4:** Configuration Drift Detection & Categorization — **PASS**
- [x] **Test 5:** Comparison Between Configuration Snapshots — **PASS**
- [x] **Test 6:** Interface Failure Creation & DOWN Detection — **PASS**
- [x] **Test 7:** Automated Recovery Recommendation Generation — **PASS**
- [x] **Test 8:** Operator Approval & Execution of Recovery Action — **PASS**
- [x] **Test 9:** Actual Cisco Command Execution from Router Prompt — **PASS**
- [x] **Test 10:** Post-Recovery State Verification & Incident Resolution — **PASS**
- [x] **Test 11:** Upstream Link Disconnect & Multi-source Detection — **PASS**
- [x] **Test 12:** Network Dependency & Cascade Blast-Radius Analysis — **PASS**
- [x] **Test 13:** Dashboard Real-Time API Endpoint Health (HTTP 200) — **PASS**
- [x] **Test 14:** Advanced Telemetry SQLite Persistence after Restart — **PASS**

---

## 💻 المتطلبات الأساسية
- نظام تشغيل: Windows 10 أو Windows 11.
- مثبت عليه: Python 3.10+ (مع تفعيل خيار Add Python to PATH).
- اختياري: VMware Workstation (في حال الرغبة بتشغيل GNS3 VM المتقدمة).
