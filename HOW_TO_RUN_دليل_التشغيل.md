# دليل التشغيل السريع الموحد للنظام
# Network Monitoring — Quick Start & Unified Control Center Guide

---

## ⚡ التشغيل بنقرة واحدة (One-Click Launch)

لأي شخص يتم إرسال هذا المشروع إليه على أي جهاز كمبيوتر يعمل بنظام Windows:

> **كل ما عليك فعله هو الضغط مرتين (Double Click) على الملف التنفيذي المباشر:**
> 
> 🟢 **`START_SYSTEM.exe`** *(أو أداة `START_SYSTEM.bat`)*

---

### ماذا يحدث عند تشغيل `START_SYSTEM.exe`؟

بمجرد الضغط مرتين على الملف، **يتم فتح كل شيء فوراً وبشكل تلقائي ومباشر بدون أي قوائم انتظار أو طلب إدخال أرقام**:

1. **تشغيل ماكينة GNS3 وخادم GNS3 Server** تلقائياً على المنفذ `3080`.
2. **نشر توبولوجي الشبكة الكاملة** وتشغيل كافة الأجهزة الافتراضية (راوترات وسويتشات وأجهزة PC).
3. **فتح محاكي GNS3 المرئي (GNS3 GUI)** مع فتح المشروع جاهزاً على الشاشة.
4. **فتح المتصفح تلقائياً** مباشرة على لوحة تحكم الشبكة: **`http://127.0.0.1:8000`**.
5. **تشغيل خادم FastAPI / Uvicorn المباشر** لبدء المراقبة ورصد الأعطال والتعافي الآلي لحظياً.

*(ملاحظة: إذا أردت فتح القائمة المخصصة للإيقاف أو فحص المنافذ، يمكنك تشغيل `python launcher.py --menu`)*

* **الخيار [4] - إعداد سويتش سيسكو:**
  لتفعيل سويتش سيسكو المدار تلقائياً (صورة Cisco IOS مرفقة وموجودة بالفعل داخل مجلد `images/IOS`).

* **الخيار [6] - فحص حالة النظام:**
  يفحص حالة المنافذ الحية ويوضح ما إذا كانت السيرفرات والماكينات الافتراضية تعمل أم لا.

---

## 🌐 تفاصيل شبكة الـ GNS3 وسيسكو المدمجة بالمشروع (100% Genuine Cisco IOS)

| الجهاز | النوع | المنفذ (Console Port) | عنوان الـ IP | الوظيفة وأوامر الـ CLI المدعومة |
| :--- | :--- | :--- | :--- | :--- |
| **R1** | **Cisco 3725 Enterprise Router** | **5000** | `192.168.10.1` | راوتر سيسكو الحقيقي: `en`, `conf t`, `int fa0/0`, `ip addr`, `shutdown`, `no shut`, `show ip int br`, `show ip route`, `show run`, `ping` |
| **SW1** | **Cisco Catalyst Managed Switch** | **5002** | `192.168.10.2` | سويتش مدار (NM-16ESW): `en`, `conf t`, `vlan 10`, `int fa1/1`, `switchport access vlan`, `shutdown`, `show vlan brief`, `show mac address-table`, `show run` |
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

### 5. المراقبة التلقائية المستمرة (Unified Autonomous Monitoring Scheduler)
- **الوظيفة:** تشغيل 9 مهام مراقبة مستقلة تعمل في الخلفية دون الحاجة لأي ضغطات يدوية:
  1. فحص الاتصال بالبينج (Device ICMP Ping - كل 30 ثانية).
  2. فحص حالة المنافذ وتغيرها (Interface Status - كل 30 ثانية).
  3. فحص الروابط والمسارات (Link Probing - كل 15 ثانية).
  4. استهلاك المعالج والذاكرة (CPU & Memory - كل 60 ثانية).
  5. حركة المرور ومعدل الأخطاء (Bandwidth & Error Drops - كل 60 ثانية).
  6. جدول التوجيه وبروتوكول OSPF (Routing & Neighbors - كل 120 ثانية).
  7. إعدادات الطبقة الثانية VLAN وSTP (كل 120 ثانية).
  8. تحليل السبب الجذري للعطل RCA (كل 15 ثانية).
  9. جمع بيانات SNMP v2c (كل 60 ثانية).
- **الحماية ومنع التعارض:** استخدام أقفال حصرية (Mutex Locks) تمنع تعارض أوامر المراقبة الآلية مع جلسات الـ CLI التفاعلية للـ Terminal، وتخطي أجهزة VPCS التي لا تدعم سيسكو.
- **التحكم المرن:** يمكنك من صفحة **Settings** تعديل الفترات الزمنية لكل مهمة، أو إيقافها مؤقتاً (Pause)، أو تشغيلها فوراً (Run Now).

### 6. مراقبة الشبكة وبروتوكول SNMP v2c ومصائد الأعطال (SNMP Traps)
- **الوظيفة:**
  - استجواب مباشر لمنافذ UDP 161 واستخراج System MIB (وصف النظام ووقت التشغيل Uptime)، وحمل المعالج CPU (5-min)، والذاكرة المستخدمة والمتاحة، وعدادات حركة المرور والـ Errors.
  - محلل شفرات متقدم لمعيار ASN.1 BER يستقبل رسائل Traps على UDP 162/1162 ويستخرج الـ VarBinds مثل رقم المنفذ `ifIndex` وحالته `linkDown`/`linkUp` ويقوم بإنشاء الحوادث وحلها تلقائياً فور عودة الخط.
- **كيفية الاستخدام:**
  - في قسم **Syslog & Traps** ستجد جدول **SNMP v2c Autonomous Poller & Device MIB Telemetry** يعرض مقاييس الأجهزة الحية، وزر **Run SNMP Poll Now** لإجراء مسح فوري لكافة الراوترات والسويتشات.

### 7. تحليل السبب الجذري الذكي متعدد الأدلة (Multi-Source RCA)
- **الوظيفة:**
  - دمج إشارات الفحص المتعددة: فشل الـ Ping + إغلاق المنفذ Interface Down + رسائل Syslog + فخاخ SNMP Traps + توبولوجي الاعتماديات.
  - حساب نسبة دقة ديناميكية (Dynamic Confidence Score تصل إلى 99%) تزيد كلما توافرت أدلة إضافية متطابقة.
  - تحديد الشبكات الفرعية المتضررة (Affected Subnets CIDR مثل `192.168.10.0/24`).
  - دمج كافة الأعطال التابعة في بلاغ عطل رئيسي واحد مع خطوات علاجية إرشادية مرقمة قابلة للتنفيذ المباشر.

### 8. استوديو إدارة الـ VLANs المتكامل (VLAN Management Studio)
- **الوظيفة:**
  - قراءة الـ VLANs الحية مباشرة من السويتشات الحقيقية عبر أوامر Cisco IOS (`show vlan-switch brief` و `show vlan brief`).
  - إنشاء VLAN جديدة بنطاق صالح (2 إلى 4094) مع اسم وصفي اختياري، ورفض الـ VLANs المحجوزة لسيسكو (1 و 1002-1005) ومنع التكرار تلقائياً.
  - تعديل وتغيير اسم VLAN موجودة (Rename).
  - حذف VLAN بأمان تام (Delete Guard): لا يسمح النظام بحذف أي VLAN إذا كانت مخصصة لأي منفذ فعال (Access Port)، منعاً لحدوث أخطاء تشغيلية.
  - تخصيص الـ VLAN للمنافذ (Assign to Port): تحويل المنفذ تلقائياً إلى وضع Access وربطه بالـ VLAN المطلوبة مع فحص وجودها مسبقاً.
  - التحقق الفعلي الصارم: النظام لا يعتبر العملية ناجحة بمجرد إرسال الأمر، بل يقوم بإعادة قراءة قاعدة الـ VLANs من السويتش للتأكد من نجاح التغيير وتوثيقه في سجل التدقيق (Audit Log).
- **كيفية الاستخدام:**
  - اضغط على أي سويتش (مثل **SW1**) ثم انتقل إلى تبويب **Configuration** وستجد قسم **VLAN Database & Studio**.

### 9. إدارة منافذ السويتش المتقدمة والأمان (Switch Port Management & Security)
- **الوظيفة:**
  - التبديل بين وضع الوصول (Access) ووضع الربط المشترك (Trunk) مع تفعيل كبسلة 802.1Q (`switchport trunk encapsulation dot1q`).
  - التحكم في السرعة (Speed: 10/100/auto) ونمط الاتصال (Duplex: half/full/auto).
  - تفعيل أمان المنافذ (Port Security): تحديد الحد الأقصى لعناوين الماك المسموح بها (`maximum <1-100>`) وسلوك المخالفة (`protect`, `restrict`, `shutdown`).
  - تسريع المنافذ والحماية من الحلقات (STP PortFast & BPDU Guard): تفعيل PortFast لمحطات العمل مع حماية BPDU لمنع الحلقات الشبكية، مع استوديو مخصص لضبط أولوية الـ Root Bridge لكل VLAN.
  - تجميع المنافذ وبروتوكول LACP (EtherChannel): ربط عدة منافذ في قناة تجميعية واحدة مع اختيار نمط LACP (`mode active / passive / on`)، وعرض ملخص القنوات الحية (`show etherchannel summary`).
  - عرض جدول عناوين الماك المتعلمة ديناميكياً (`show mac-address-table`).
- **كيفية الاستخدام:**
  - من صفحة الجهاز في تبويب **Interfaces**، اضغط على زر **Configure** بجانب أي منفذ، واختر الإعداد المطلوب من القائمة مع معاينة حية للأوامر قبل الإرسال. وفي تبويب **Configuration** يمكنك استعراض Spanning Tree و MAC Table و EtherChannel بنقرة واحدة.

### 10. إعدادات الراوترات وبروتوكول OSPF وخادم DHCP (Router Provisioning)
- **الوظيفة:**
  - إعداد العناوين والشبكات الفرعية وتفعيل عميل DHCP على المنافذ (`ip address dhcp`).
  - تفعيل وضبط التوجيه الديناميكي OSPF: إنشاء عملية التوجيه (`router ospf <id>`)، تحديد معرف الراوتر (`router-id`)، وإعلان الشبكات مع قناع الوايلدكارد ومنطقة التوجيه (`network <net> <wildcard> area <area>`).
  - استعراض جيران بروتوكول OSPF الحقيقيين وحالة المجاورة مباشرة عبر زر **OSPF Neighbors** (`show ip ospf neighbor`).
  - تفعيل خادم DHCP على الراوتر: إنشاء حوض العناوين (`ip dhcp pool`)، تحديد الشبكة، والبوابة الافتراضية، وخوادم DNS، واستبعاد نطاق العناوين الثابتة (`ip dhcp excluded-address`).
  - استعراض عناوين الـ DHCP المؤجرة وحالة الحوض (`show ip dhcp binding`).
- **كيفية الاستخدام:**
  - عند فتح صفحة الراوتر (مثل **R1**) والانتقال إلى تبويب **Configuration**، ستجد أزرار **OSPF Routing** و **OSPF Neighbors** و **DHCP Server** لضبط ومراقبة الإعدادات بضغطة زر.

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

## 🧪 تشغيل حزم الاختبارات الآلية الشاملة (All Automated Test Suites)

تم تضمين 4 حزم اختبارات آلية شاملة ومستقلة للتحقق من كافة جوانب النظام:

### 1. اختبارات الوحدة والتكامل (Pytest Suite - 69 اختباراً):
```powershell
pytest tests/ -v
```
*(النتيجة المعتمدة: **69 / 69 PASS بنسبة 100%** تشمل اختبارات المجدول التلقائي وSNMP v2c والـ RCA واستوديو الـ VLANs وإعدادات السويتشات والراوترات)*

### 2. اختبار تثبيت ومعالجة الأخطاء (Scenarios A through F):
```powershell
python scripts/verify_bug_fixes_and_stabilization.py
```
*(النتيجة المعتمدة: **ALL SCENARIOS VERIFIED SUCCESSFULLY. ZERO DEFECTS FOUND.**)*

### 3. اختبار الميزات المتقدمة الحية مع أجهزة سيسكو (14 اختباراً):
```powershell
python scripts/verify_advanced_features.py
```
*(النتيجة المعتمدة: **14 / 14 PASS بنسبة 100%**)*

### 4. اختبار ميزات المراقبة الخمسة عشر (15 اختباراً):
```powershell
python scripts/verify_features.py
```
*(النتيجة المعتمدة: **15 / 15 PASS بنسبة 100%**)*

### 5. فحص حالة النظام والمسارات والمنافذ الحية:
```powershell
python launcher.py --health
```

---

## 💻 المتطلبات الأساسية
- نظام تشغيل: Windows 10 أو Windows 11 (أو Linux).
- مثبت عليه: Python 3.10+ (مع تفعيل خيار Add Python to PATH).
- اختياري: VMware Workstation (في حال الرغبة بتشغيل GNS3 VM المتقدمة، أو الاعتماد كلياً على المحاكي المدمج).

---

## 📚 وثائق وتقارير المشروع الهامة (Project Deliverables)

- 📋 [تقرير معالجة العيوب الفنية (FIX_REPORT.md)](FIX_REPORT.md) — تقرير تدقيق هندسي يوضح الإصلاحات الجذرية في مناطق العيوب الـ 10.
- 📊 [تقرير الاختبارات المؤتمتة (TEST_REPORT.md)](TEST_REPORT.md) — مصفوفة النتائج والأدلة الحية لـ 91 فحصاً بنسبة نجاح 100%.
- 📘 [دليل التوثيق الفني الكامل (README.md)](README.md) — التوثيق الرئيسي للنظام وهيكل الكود وقائمة الـ REST APIs.
- ⚙️ [دليل التثبيت التفصيلي (docs/INSTALLATION_GUIDE.md)](docs/INSTALLATION_GUIDE.md) — خطوات التثبيت وإعداد البيئة.
- 🎓 [دليل العرض للجنة المناقشة (docs/DEMONSTRATION_GUIDE.md)](docs/DEMONSTRATION_GUIDE.md) — سيناريو العرض التقديمي المباشر للجنة.
- 📜 [سجل التغييرات وإصدارات النظام (CHANGELOG.md)](CHANGELOG.md) — تاريخ الإصدارات والتحسينات المضافة.
