#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Builds the comprehensive Arabic Graduation Project Defense Guide:
- docs/arabic_defense_guide.html
- دليل_مناقشة_مشروع_التخرج_NetFault_NOC.pdf
Updated with the official thesis title, platform brand, and sequential 1-9 BMC.
"""

import os
import subprocess
import sys

HTML_PATH = os.path.abspath("docs/arabic_defense_guide.html")
PDF_PATH = os.path.abspath("دليل_مناقشة_مشروع_التخرج_NetFault_NOC.pdf")
CHROME_PATH = r"C:\Program Files\Google\Chrome\Application\chrome.exe"

html_content = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
<meta charset="UTF-8">
<title>دليل مناقشة مشروع التخرج — NetFault NOC – Network Fault Detection and Management System</title>
<style>
  @page {
    size: A4 portrait;
    margin: 18mm 15mm 18mm 15mm;
    @bottom-left {
      content: "صفحة " counter(page);
      font-size: 8.5pt;
      font-family: 'Segoe UI', Tahoma, Arial, sans-serif;
      color: #64748b;
      font-weight: bold;
    }
    @bottom-right {
      content: "NetFault NOC – Network Fault Detection and Management System — دليل المناقشة";
      font-size: 8pt;
      font-family: 'Segoe UI', Tahoma, Arial, sans-serif;
      color: #94a3b8;
    }
  }

  body {
    direction: rtl;
    text-align: justify;
    font-family: 'Segoe UI', Tahoma, Arial, sans-serif;
    color: #1e293b;
    line-height: 1.6;
    font-size: 9.8pt;
    margin: 0;
    padding: 0;
  }

  .page-break { page-break-before: always; }
  .no-break { page-break-inside: avoid; }

  /* Cover Page */
  .cover-page {
    height: 94vh;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    text-align: center;
    border: 3px double #1e3a8a;
    padding: 35px 25px;
    box-sizing: border-box;
    background: linear-gradient(180deg, #f8fafc 0%, #f1f5f9 100%);
  }
  .univ-header {
    font-size: 14pt;
    font-weight: 800;
    color: #1e3a8a;
    letter-spacing: 1px;
    margin-bottom: 4px;
  }
  .dept-header {
    font-size: 11pt;
    color: #475569;
    font-weight: 700;
    margin-bottom: 18px;
  }
  .cover-badge {
    display: inline-block;
    background: #0284c7;
    color: white;
    font-size: 10pt;
    font-weight: 700;
    padding: 5px 20px;
    border-radius: 20px;
    margin-bottom: 20px;
  }
  .project-title {
    font-size: 20pt;
    font-weight: 900;
    color: #0f172a;
    line-height: 1.35;
    margin: 10px 0 6px 0;
  }
  .project-subtitle {
    font-size: 13pt;
    color: #0369a1;
    font-weight: 700;
    max-width: 90%;
    margin: 6px auto 16px auto;
  }
  .cover-divider {
    width: 100px;
    height: 4px;
    background: #0284c7;
    margin: 12px auto;
    border-radius: 2px;
  }
  .cover-center-box {
    margin: 25px auto;
    padding: 20px 30px;
    background: white;
    border: 1.5px solid #cbd5e1;
    border-radius: 12px;
    max-width: 82%;
    box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.05);
  }
  .cover-footer {
    font-size: 9.5pt;
    color: #64748b;
    font-weight: 700;
  }

  /* Typography */
  h1 {
    color: #0f172a;
    font-size: 16.5pt;
    font-weight: 800;
    border-bottom: 2.5px solid #0284c7;
    padding-bottom: 5px;
    margin-top: 0;
    margin-bottom: 14px;
  }
  h2 {
    color: #1e3a8a;
    font-size: 12pt;
    font-weight: 700;
    margin-top: 18px;
    margin-bottom: 8px;
    border-right: 4px solid #0284c7;
    padding-right: 8px;
  }
  h3 {
    color: #0369a1;
    font-size: 10.5pt;
    font-weight: 700;
    margin-top: 14px;
    margin-bottom: 6px;
  }
  p { margin: 0 0 9px 0; }

  /* Boxes & Alerts */
  .box { padding: 10px 14px; border-radius: 6px; margin: 12px 0; font-size: 9.3pt; }
  .box-info { background: #f0f9ff; border: 1px solid #bae6fd; border-right: 4px solid #0284c7; color: #0369a1; }
  .box-success { background: #f0fdf4; border: 1px solid #bbf7d0; border-right: 4px solid #16a34a; color: #166534; }
  .box-warning { background: #fffbeb; border: 1px solid #fde68a; border-right: 4px solid #f59e0b; color: #92400e; }
  .box-question {
    background: #ffffff;
    border: 1.5px solid #cbd5e1;
    border-right: 5px solid #1e3a8a;
    border-radius: 8px;
    padding: 12px 16px;
    margin: 14px 0;
    box-shadow: 0 2px 4px rgba(0,0,0,0.03);
    page-break-inside: avoid;
  }
  .q-title {
    font-weight: 800;
    color: #1e3a8a;
    font-size: 10.5pt;
    margin-bottom: 6px;
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .q-ans { color: #334155; font-size: 9.5pt; line-height: 1.6; }
  .talking-point {
    background: #f8fafc;
    border: 1px dashed #0284c7;
    border-radius: 6px;
    padding: 8px 12px;
    margin: 8px 0;
    font-style: normal;
    color: #0c4a6e;
    font-weight: 600;
  }

  table { width: 100%; border-collapse: collapse; margin: 12px 0; font-size: 8.8pt; }
  th { background: #1e293b; color: #ffffff; font-weight: 700; text-align: right; padding: 7px 10px; border: 1px solid #334155; }
  td { padding: 6px 10px; border: 1px solid #cbd5e1; vertical-align: top; }
  tr:nth-child(even) td { background: #f8fafc; }

  .badge { display: inline-block; padding: 2px 8px; border-radius: 4px; font-size: 8pt; font-weight: 700; }
  .badge-primary { background: #e0f2fe; color: #0369a1; border: 1px solid #bae6fd; }
  .badge-success { background: #dcfce7; color: #15803d; border: 1px solid #bbf7d0; }
  .badge-danger { background: #fee2e2; color: #b91c1c; border: 1px solid #fecaca; }
  .badge-amber { background: #fef3c7; color: #b45309; border: 1px solid #fde68a; }

  code {
    background: #f1f5f9;
    padding: 2px 5px;
    border-radius: 3px;
    color: #0f172a;
    font-family: 'Consolas', monospace;
    font-size: 8.8pt;
    direction: ltr;
    display: inline-block;
  }

  .toc-item { display: flex; justify-content: space-between; margin: 5px 0; font-size: 9.3pt; }
  .toc-dots { flex: 1; border-bottom: 1px dotted #94a3b8; margin: 0 8px 4px 8px; }
  .toc-chapter { font-weight: 800; color: #0f172a; margin-top: 10px; font-size: 10pt; }
</style>
</head>
<body>

<!-- ========================================== -->
<!-- الغلاف الرسمي                               -->
<!-- ========================================== -->
<div class="cover-page">
  <div>
    <div class="univ-header">كلية الحاسبات والمعلومات</div>
    <div class="dept-header">قسم علوم الحاسب — Department of Computer Science (CS)</div>
    <div class="cover-badge">دليل الدفاع والمناقشة الأكاديمية — العام الأكاديمي 2026 / 2027</div>
    
    <div class="cover-divider"></div>
    <h1 class="project-title">
      تصميم وتطوير نظام ذكي لمراقبة الشبكات وكشف الأعطال والإدارة المؤتمتة
    </h1>
    <div class="project-subtitle">
      NetFault NOC – Network Fault Detection and Management System
    </div>
    <p style="font-size: 10pt; color: #475569; max-width: 85%; margin: 0 auto;">
      مرجع شامل باللغة العربية يوضح استراتيجية إلقاء العرض التقديمي، وشرح كل فصل ورسمة هندسية، ومصفوفة نموذج العمل التجاري المرتبة 1 إلى 9، وبنك الأسئلة المتوقعة مع الإجابات المفحمة، وخطة العرض العملي الحي (Live Demo).
    </p>
  </div>

  <div class="cover-center-box">
    <div style="font-size: 12pt; font-weight: 800; color: #1e3a8a; margin-bottom: 6px;">
      مشروع تخرج بكالوريوس علوم الحاسب (B.Sc. Capstone Defense)
    </div>
    <div style="font-size: 10pt; color: #0284c7; font-weight: 700; margin-bottom: 4px;">
      المسار التخصصي: أنظمة الشبكات، المراقبة المؤتمتة، ونماذج الأعمال البرمجية (Open-Core SaaS)
    </div>
    <div style="font-size: 9pt; color: #64748b;">
      Design and Development of an Intelligent Network Monitoring, Fault Detection, and Automated Management System
    </div>
  </div>

  <div class="cover-footer">
    العام الأكاديمي: 2026 — 2027 | إعداد فريق مشروع التخرج — قسم علوم الحاسب
  </div>
</div>

<div class="page-break"></div>

<!-- ========================================== -->
<!-- فهرس دليل المناقشة                         -->
<!-- ========================================== -->
<h1>فهرس دليل الدفاع والمناقشة الأكاديمية</h1>
<p>
  تم إعداد هذا الدليل ليكون سلاحك الكامل في غرفة المناقشة أمام لجنة التحكيم. يحتوي الدليل على خطة عمل مدروسة تضمن لك أعلى درجات التقييم (امتياز مع مرتبة الشرف A+ بإذن الله):
</p>

<div class="toc-item toc-chapter"><span>الباب الأول: خطة العرض وسكريبت التقديم (Presentation Pitch Script)</span><span>صفحة 3</span></div>
<div class="toc-item"><span>1.1 كيف تفتتح العرض التقديمي بثقة واحترافية (أول دقيقتين)</span><span class="toc-dots"></span><span>3</span></div>
<div class="toc-item"><span>1.2 سكريبت العرض الكامل دقيقة بدقيقة (الـ 10 دقائق الحاسمة)</span><span class="toc-dots"></span><span>3</span></div>

<div class="toc-item toc-chapter"><span>الباب الثاني: الملخص الذكي لفصول كتاب التوثيق الأربعة</span><span>صفحة 4</span></div>
<div class="toc-item"><span>2.1 الفصل الأول (Introduction): المشكلة الحقيقية والأهداف الـ 5 الذكية</span><span class="toc-dots"></span><span>4</span></div>
<div class="toc-item"><span>2.2 الفصل الثاني (Literature Review): بروتوكولات الشبكة والفجوة البحثية</span><span class="toc-dots"></span><span>4</span></div>
<div class="toc-item"><span>2.3 الفصل الثالث (System Analysis): المتطلبات وتبرير اختيار Agile/Scrum</span><span class="toc-dots"></span><span>4</span></div>
<div class="toc-item"><span>2.4 الفصل الرابع (System Design): المعمارية ثلاثية الطبقات والأقفال</span><span class="toc-dots"></span><span>4</span></div>

<div class="toc-item toc-chapter"><span>الباب الثالث: الدليل الهندسي لشرح المخططات الرسومية الـ 8</span><span>صفحة 5</span></div>
<div class="toc-item"><span>3.1 كيفية شرح مخططات تدفق البيانات DFD Level 0 و DFD Level 1</span><span class="toc-dots"></span><span>5</span></div>
<div class="toc-item"><span>3.2 كيفية شرح مخطط المعمارية ومخطط Use Case ومخطط النشاط Activity</span><span class="toc-dots"></span><span>5</span></div>
<div class="toc-item"><span>3.3 كيفية شرح مخطط التسلسل Sequence ومخطط الكلاسات Class ومخطط الـ ERD</span><span class="toc-dots"></span><span>6</span></div>

<div class="toc-item toc-chapter"><span>الباب الرابع: بنك الأسئلة المتوقعة في المناقشة والإجابات المفحمة</span><span>صفحة 7</span></div>
<div class="toc-item"><span>4.1 أسئلة هندسة البرمجيات والـ Concurrency والأقفال البرمجية</span><span class="toc-dots"></span><span>7</span></div>
<div class="toc-item"><span>4.2 أسئلة شبكات الحاسب وبروتوكولات سيسكو (VLAN, STP, OSPF, RCA)</span><span class="toc-dots"></span><span>8</span></div>
<div class="toc-item"><span>4.3 أسئلة قواعد البيانات وضمان جودة الاختبارات (Unit Testing & UI)</span><span class="toc-dots"></span><span>9</span></div>

<div class="toc-item toc-chapter"><span>الباب الخامس: سيناريو العرض العملي الحي (Live Demo Script)</span><span>صفحة 10</span></div>
<div class="toc-item"><span>5.1 الخطوات المضمونة لتنفيذ الديمو أمام الدكاترة بنجاح</span><span class="toc-dots"></span><span>10</span></div>
<div class="toc-item"><span>5.2 خطة الطوارئ لو حدث أي طارئ فني غير متوقع</span><span class="toc-dots"></span><span>10</span></div>

<div class="toc-item toc-chapter"><span>الباب السادس: نموذج العمل التجاري المرتب 1 إلى 9 (Business Model Canvas)</span><span>صفحة 11</span></div>
<div class="toc-item"><span>6.1 مصفوفة الأبعاد التسعة مرتبة بالتسلسل 1/2/3 ودراسة الجدوى</span><span class="toc-dots"></span><span>11</span></div>
<div class="toc-item"><span>6.2 إجابة سؤال المناقشة: كيف تحول المشروع لشركة ناشئة وتحقق أرباحاً؟</span><span class="toc-dots"></span><span>12</span></div>

<div class="page-break"></div>

<!-- ========================================== -->
<!-- الباب الأول: سكريبت العرض التقديمي          -->
<!-- ========================================== -->
<h1>الباب الأول: خطة العرض وسكريبت التقديم (Presentation Script)</h1>

<h2>1.1 كيف تفتتح العرض التقديمي بثقة واحترافية (أول دقيقتين)</h2>
<p>
  أهم دقيقتين في المناقشة هما البداية؛ لجنة التحكيم تأخذ انطباعها الأول عن تمكنك وشخصيتك الهندسية من الكلمات الأولى. لا تبدأ بكلام تقني جاف أو تسرد الأكواد، بل ابدأ بمشكلة واقعية تمس عالم الأعمال اليوم:
</p>

<div class="talking-point">
  "بسم الله الرحمن الرحيم، السادة أعضاء لجنة المناقشة والتحكيم الموقرين، أهلاً بكم.<br>
  يسعدنا اليوم أن نقدم لكم مشروع تخرجنا بعنوان:<br>
  <strong>Design and Development of an Intelligent Network Monitoring, Fault Detection, and Automated Management System</strong><br>
  المعروف بمنصة <strong>NetFault NOC</strong>.<br>
  في العالم الرقمي اليوم، تُعد شبكات الشركات الكبرى (Enterprise Networks) هي الشريان الحيوي الذي تقوم عليه كافة الخدمات البنكية والحكومية والسحابية. وتطالب الشركات بنسبة إتاحة تصل إلى <strong>99.999% (خمس تسعات)</strong>، حيث أن أي توقف مفاجئ في سويتش رئيسي أو راوتر مركزي يعني خسائر بآلاف الدولارات في الدقيقة الواحدة.<br>
  ومع ذلك، تواجه مراكز إدارة الشبكات التقليدية (Legacy NOCs) معضلتين قاتلتين: <strong>أولاً:</strong> ارتفاع زمن استكشاف الأعطال (High MTTR) بسبب التعامل بطريقة رد الفعل اليدوية. <strong>وثانياً:</strong> طوفان الإنذارات التابعة (Alert Storm)؛ فعند انقطاع كابل رئيسي، تطلق عشرات السويتشات وأجهزة الكمبيوتر إنذارات في نفس الثانية، مما يشتت المهندس عن تحديد العطل الأصلي.<br>
  من هنا جاء مشروعنا <strong>NetFault NOC</strong>: منصة ويب مؤتمتة ومفتوحة المصدر تجمع بين المراقبة الدورية فائقة السرعة، ومحرك ذكي لكشف الأسباب الجذرية (RCA Engine)، واستوديوهات تحكم متكاملة لعتاد سيسكو دون أي تصادم للأوامر، مع نموذج عمل تجاري مستدام (Open-Core Business Model)."
</div>

<h2>1.2 سكريبت العرض الكامل دقيقة بدقيقة (جدول الـ 10 دقائق)</h2>
<table>
  <thead>
    <tr>
      <th style="width: 15%;">الدقيقة</th>
      <th style="width: 25%;">الموضوع</th>
      <th style="width: 60%;">ماذا تقوله وما تعرضه على الشاشة</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>00:00 – 02:00</strong></td>
      <td>المقدمة والمشكلة الحقيقية</td>
      <td>ألقِ الافتتاحية السابقة، واعرض شريحة المشاكل الأربع (MTTR, Alert Storm, Concurrency Crash, Closed Tools).</td>
    </tr>
    <tr>
      <td><strong>02:00 – 03:30</strong></td>
      <td>الحل المقترح والأهداف الذكية</td>
      <td>اشرح معمارية <strong>NetFault NOC</strong> ومحاورها الأربعة (Telemetry, RCA Engine, CLI Mutex, Provisioning Studios).</td>
    </tr>
    <tr>
      <td><strong>03:30 – 05:00</strong></td>
      <td>الفجوة البحثية والأنظمة المقارنة</td>
      <td>اعرض جدول المقارنة (صفحة 8 في الكتاب) ووضح كيف يتفوق مشروعك على SolarWinds و Zabbix بكونه مجانياً ويدعم GNS3 بمزامنة حية.</td>
    </tr>
    <tr>
      <td><strong>05:00 – 06:30</strong></td>
      <td>تحليل النظام ومنهجية Agile</td>
      <td>اشرح مخطط الـ DFD ومخططات الـ UML، وبرر لماذا فضلت منهجية Agile/Scrum على Waterfall في برمجيات الشبكات.</td>
    </tr>
    <tr>
      <td><strong>06:30 – 08:30</strong></td>
      <td>العرض العملي الحي (Live Demo)</td>
      <td>افتح لوحة التحكم الحية، واعرض الخريطة التفاعلية، ونفذ أمر كونسول، ثم افصل كابلاً أمامهم ليروا استجابة الـ RCA الفورية وتحديد العطل خلال 3 ثوانٍ!</td>
    </tr>
    <tr>
      <td><strong>08:30 – 09:30</strong></td>
      <td>نموذج العمل التجاري (BMC)</td>
      <td>اعرض مصفوفة نموذج العمل التجاري المرتبة 1 إلى 9، واشرح نموذج الـ Open-Core وكيف يتحول المشروع لشركة SaaS مربحة.</td>
    </tr>
    <tr>
      <td><strong>09:30 – 10:00</strong></td>
      <td>الخاتمة وفتح باب الأسئلة</td>
      <td>لخص نتائج الاختبارات (69 اختبار بنجاح 100%)، واشكر اللجنة باحترام، وقل: "والآن نتشرف بالاستماع لملاحظات وأسئلة السادة المناقشين."</td>
    </tr>
  </tbody>
</table>

<div class="page-break"></div>

<!-- ========================================== -->
<!-- الباب الثاني: ملخص الفصول الأربعة           -->
<!-- ========================================== -->
<h1>الباب الثاني: الملخص الذكي لفصول كتاب التوثيق الأربعة</h1>

<h2>2.1 الفصل الأول (Introduction): الأهداف الذكية الخمسة (SMART Objectives)</h2>
<p>
  في هذا الفصل أثبتنا أن المشروع ليس مجرد واجهة عادية، بل نظام هندسي مقاس بأهداف ذكية محددة:
</p>
<ul>
  <li><strong>الهدف الأول: كشف الأعطال في أقل من 5 ثوانٍ:</strong> استخدام فاحص دوري غير حاجز (Asynchronous Poller) يقيس الـ Ping وحالات المنافذ دورياً.</li>
  <li><strong>الهدف الثاني: دقة 100% في عزل السبب الجذري:</strong> محرك الـ RCA يحلل الاعتماديات الشجرية ويفرق بين العطل الأصلي والأعراض التابعة.</li>
  <li><strong>الهدف الثالث: صفر تصادم لأوامر الكونسول (0% Contention):</strong> نظام أقفال عتادية يمنع تداخل أوامر التلنت عند فحص الأجهزة في الخلفية.</li>
  <li><strong>الهدف الرابع: مزامنة حية ثنائية الاتجاه مع GNS3 خلال 2.5 ثانية:</strong> استيراد التوبولوجي والإحداثيات والروابط تلقائياً بدون تدخل يدوي.</li>
  <li><strong>الهدف الخامس: واجهة مستخدم ثابتة بدون أي وميض (Zero-Jitter UI):</strong> عزل شاشات التكوين (VLAN / STP / OSPF) في كاش فوري بالمتصفح يمنع اختفاء التابات أثناء التحديث الدوري.</li>
</ul>

<h2>2.2 الفصل الثاني (Literature Review): الفجوة البحثية والأساس النظري</h2>
<ul>
  <li><strong>البروتوكولات المدعومة:</strong> ICMP لقياس الـ Latency، SNMP لقراءة الـ MIBs وحالات المنافذ، IEEE 802.1Q للـ VLANs، IEEE 802.1D لمنع حلقات الـ Switching عبر الـ Spanning Tree، و OSPF للتوجيه الديناميكي.</li>
  <li><strong>الفجوة البحثية (The Research Gap):</strong>
    <div class="box box-warning">
      "البرامج التجارية مثل SolarWinds قوية ولكنها مغلقة المصدر ومكلفة جداً ومنفصلة عن محاكيات الشبكات، بينما بيئات المحاكاة مثل GNS3 تحاكي عتاد سيسكو ولكنها تفتقر لمنظومة مراقبة متكاملة وسجل تاريخي للأعطال. مشروع NetFault NOC سد هذه الفجوة بدمج محاكاة سيسكو الحقيقية مع مركز عمليات ويب مفتوح وخفيف يحلل الأعطال تلقائياً."
    </div>
  </li>
</ul>

<h2>2.3 الفصل الثالث (System Analysis): تبرير Agile/Scrum</h2>
<p>
  لماذا Agile وليس Waterfall؟ لأن ربط البرمجيات بمنافذ عتاد الشبكة (Serial & Telnet Sockets) ينطوي على مفاجآت تجريبية (Empirical Uncertainty): سرعات استجابة متفاوتة، طرق طباعة مختلفة لمخرجات الأجهزة، واحتمالية تداخل الأوامر. ساعدنا نموذج الـ Sprints على بناء ميزة تلو الأخرى والتحقق منها معملياً.
</p>

<h2>2.4 الفصل الرابع (System Design): المعمارية ثلاثية الطبقات</h2>
<ul>
  <li><strong>طبقة العرض (Presentation Tier):</strong> لوحة تحكم SPA تفاعلية مبنية بـ HTML5 Canvas و JavaScript، مع كاش فوري للواجهة لمنع وميض الشاشة.</li>
  <li><strong>طبقة التطبيق (Application Tier):</strong> خادم FastAPI مع مدير الأقفال <code>CLIManager Mutex</code> ومحرك <code>RCAEngine</code>.</li>
  <li><strong>طبقة البيانات والمحاكاة (Data Tier):</strong> قاعدة بيانات SQLite بوضع WAL المتزامن، مرتبطة بمحاكي GNS3 وعتاد سيسكو (C3725 / C7200 / VPCS).</li>
</ul>

<div class="page-break"></div>

<!-- ========================================== -->
<!-- الباب الثالث: شرح المخططات الهندسية الـ 8    -->
<!-- ========================================== -->
<h1>الباب الثالث: الدليل الهندسي لشرح المخططات الرسومية الـ 8</h1>
<p>
  عندما يطلب منك الدكتور فتح صفحة معينة في ملف الـ PDF وشرح الرسمة الموجودة بها، استخدم هذا السكريبت المركز لكل رسمة:
</p>

<h2>3.1 مخططات الفصل الثالث (Data Flow Diagrams)</h2>
<div class="box box-info">
  <strong>1. مخطط DFD Level 0 (Context Diagram — صفحة 11):</strong><br>
  "يوضح هذا المخطط حدود نظام NetFault NOC كدائرة مركزية (Process 0.0). يرتبط النظام بثلاث جهات خارجية: مهندس الشبكة الذي يرسل الأوامر ويستقبل الإنذارات، ومحاكي GNS3 الذي يزودنا بهيكل التوبولوجي والعتاد، وقاعدة بيانات SQLite التي تحفظ تاريخ الأعطال وسجلات الفحص."
</div>

<div class="box box-info">
  <strong>2. مخطط DFD Level 1 (Process Decomposition — صفحة 12):</strong><br>
  "يفكك هذا المخطط النظام الداخلي إلى 5 عمليات متتابعة: عملية المزامنة (1.0) تكتشف العتاد، عملية الفحص (2.0) ترسل الـ Pings، عملية تحليل الأعطال (3.0) ترصد العطل وتطلق الـ RCA، عملية إدارة الإعدادات (4.0) تطبق أوامر سيسكو، وعملية خادم الويب (5.0) تعرض لوحة التحكم للمهندس."
</div>

<h2>3.2 مخططات الفصل الرابع (UML Modeling Diagrams)</h2>
<div class="box box-info">
  <strong>3. مخطط المعمارية (Multi-Tier Architecture — صفحة 14):</strong><br>
  "يوضح المعمارية ثلاثية الطبقات (Presentation, Logic, Data & Hardware)، ويوضح كيف يعزل خادم FastAPI طلبات الويب عن كونسول أجهزة سيسكو عبر طبقة أقفال برمجية محكمة."
</div>

<div class="box box-info">
  <strong>4. مخطط حالات الاستخدام (Use Case Diagram — صفحة 15):</strong><br>
  "يوضح وظائف النظام وحدوده. يضم 3 ممثلين (Actors): مشغل الشبكة (Operator)، ومدير الشبكة (Admin)، والجدول التلقائي (System Scheduler). وتظهر علاقات الـ <code>&lt;&lt;include&gt;&gt;</code> الإجبارية مثل وجوب حجز القفل (Acquire Mutex) قبل تنفيذ أي أمر CLI، وفحص الناتج (Verify Output) قبل تأكيد إنشاء الـ VLAN."
</div>

<div class="box box-info">
  <strong>5. مخطط النشاط (Activity Diagram — صفحة 16):</strong><br>
  "يوضح شجرة اتخاذ القرار داخل محرك المراقبة والـ RCA: الفحص الدوري يكتشف هبوط منفذ -> المحرك يسأل: هل الجهاز الأبوي منقطع؟ -> إذا نعم: يعتبره عرضاً تابعاً (Symptom) ويحجب الإنذار الزائد -> إذا لا: يحدده كسبب جذري أصلي (Root Cause) ويلون الرابط بالأحمر ويخطر المهندس."
</div>

<div class="box box-info">
  <strong>6. مخطط التسلسل الزمني (Sequence Diagram — صفحة 17):</strong><br>
  "يوضح الرسائل الزمنية عند تنفيذ أمر كونسول: المتصفح يطلب تنفيذ أمر -> خادم FastAPI يطلب حجز الـ Mutex -> إذا كان الجهاز متاحاً: ينفذ الأمر ويحرر القفل فوراً بكود 200 -> إذا كان الجهاز مشغولاً بفحص دوري: يرفض الطلب بأدب ويطلب من المتصفح الانتظار ثانية واحدة دون حدوث أي Crash."
</div>

<div class="box box-info">
  <strong>7. مخطط الفئات البرمجية (Class Diagram — صفحة 18):</strong><br>
  "يوضح الكلاسات البرمجية للكود بالباك إند: كلاس <code>GNS3Client</code> للمزامنة، وكلاس <code>CLIManager</code> الحاوي لقاموس الأقفال <code>_device_locks</code>، وكلاس <code>MonitoringEngine</code> للفحص الدوري، وكلاس <code>RCAEngine</code> الحاوي لخوارزمية تتبع الأعطال الشجرية."
</div>

<div class="box box-info">
  <strong>8. مخطط الكيانات والعلاقات (ERD — صفحة 19):</strong><br>
  "يوضح جداول قاعدة البيانات: جدول الأجهزة يرتبط بعلاقة (1:N) مع جدول المنافذ <code>INTERFACES</code>، وجدول النسخ الاحتياطية <code>CONFIG_BACKUPS</code>، بينما يسجل جدول <code>FAULT_INCIDENTS</code> تفاصيل الأعطال وأسبابها الجذرية وتوقيت حدوثها وحلها."
</div>

<div class="page-break"></div>

<!-- ========================================== -->
<!-- الباب الرابع: بنك الأسئلة المتوقعة          -->
<!-- ========================================== -->
<h1>الباب الرابع: بنك الأسئلة المتوقعة في المناقشة والإجابات المفحمة</h1>

<h2>4.1 أسئلة هندسة البرمجيات والتزامن (Software Engineering & Concurrency)</h2>

<div class="box-question">
  <div class="q-title">س1: ما هي مشكلة التزامن (Concurrency Issue) التي واجهتكم في كونسول سيسكو وكيف حللتموها؟</div>
  <div class="q-ans">
    <strong>الإجابة الهندسية:</strong> راوترات وسويتشات سيسكو تخصص منفذ كونسول تسلسلي وحيداً (Single-Stream Telnet Socket). إذا حاول فاحص الخلفية إرسال أمر في نفس اللحظة التي يكتب فيها المهندس أمراً من المتصفح، يحدث تصادم وتداخل في الحروف (Command Interleaving) أو ينهار الاتصال ويظهر خطأ 429 Too Many Requests.<br>
    <strong>الحل المطبق:</strong> قمنا بتطوير نظام أقفال غير حاجزة داخل كلاس <code>CLIManager</code>:
    <code>_device_locks: Dict[int, threading.Lock] = {}</code>. كل طلب يفحص القفل أولاً عبر <code>lock.acquire(blocking=False)</code>؛ إن كان حراً يحجزه وينفذ الأمر ثم يحرره في بلوك <code>finally</code>. وإن كان محجوزاً، يُرجع رداً مهذباً بأن الجهاز مشغول حالياً دون أن ينهار النظام أو تتجمد الطرفية.
  </div>
</div>

<div class="box-question">
  <div class="q-title">س2: لماذا استخدمتم خادم FastAPI تحديداً بدلاً من Django أو Flask؟</div>
  <div class="q-ans">
    <strong>الإجابة:</strong> لأن أنظمة مراقبة الشبكات (NOCs) تعتمد بنسبة 90% على عمليات الإدخال والإخراج غير المتزامنة (I/O Bound Operations) مثل إرسال آلاف الـ Pings وفتح قنوات الـ Sockets والـ WebSockets. يتميز FastAPI باعتماده على محرك Asynchronous ASGI المبني فوق <code>asyncio</code> و <code>uvicorn</code>، مما يسمح له بمعالجة آلاف الطلبات المتزامنة بأقل استهلاك ممكن للذاكرة والـ CPU.
  </div>
</div>

<div class="box-question">
  <div class="q-title">س3: كيف تضمنون استقرار واجهة المستخدم ومنع وميض العناصر (Zero-DOM Jitter)؟</div>
  <div class="q-ans">
    <strong>الإجابة:</strong> مشكلة الـ DOM Flickering تحدث عندما تقوم دورة الفحص الدوري (كل 15 ثانية) بإعادة بناء عناصر الشاشة من الصفر. قمنا بحل ذلك عبر استراتيجيتين: <strong>أولاً:</strong> عزل تبويب الإعدادات (VLAN, STP, OSPF) في كاش محلي بالمتصفح (<code>deviceConfigCache</code>). <strong>وثانياً:</strong> التحديث الموضعي (In-place Badge Updates) لعدادات وحالات المنافذ فقط دون إعادة رسم الـ DOM بالكامل.
  </div>
</div>

<div class="page-break"></div>

<h2>4.2 أسئلة شبكات الحاسب وبروتوكولات سيسكو (Networking & Protocols)</h2>

<div class="box-question">
  <div class="q-title">س4: كيف يعمل محرك تحليل الأسباب الجذرية (RCA Engine) رياضياً وبرمجياً؟</div>
  <div class="q-ans">
    <strong>الإجابة:</strong> يعتمد المحرك على نظرية المخططات (Graph Theory). يقوم النظام بتمثيل الشبكة كـ Directed Acyclic Graph (DAG) تكون فيه السويتشات الرئيسية والراوترات المركزية هي العقد الأبوية (Parent Nodes) والأجهزة الفرعية هي الأبناء (Child Nodes).<br>
    عند انقطاع الاتصال بعدة أجهزة دفعة واحدة، يقوم النظام بعملية <strong>Topological Breadth-First Traversal</strong> صعوداً نحو المنبع (Upstream). إذا وجد أن الكابل الأم أو المنفذ الرئيسي واقع، يصنف كل الأجهزة التابعة كـ "أعراض تابعة" (Cascading Symptoms) ويحجب إنذاراتها المزعجة، ويضع وسم <strong>ROOT CAUSE</strong> باللون الأحمر فقط على الكابل أو المنفذ المسبب، مما يقلل زمن التشخيص بنسبة تزيد عن 80%.
  </div>
</div>

<div class="box-question">
  <div class="q-title">س5: ما هو استوديو Spanning Tree (STP) وما الفائدة التشغيلية للتحكم في الـ Root Priority؟</div>
  <div class="q-ans">
    <strong>الإجابة:</strong> في شبكات سيسكو من الطبقة الثانية (Layer 2 Switching)، يعمل بروتوكول STP (802.1D) على منع الحلقات التكرارية (Switching Loops) عبر انتخاب سويتش رئيسي يسمى الـ Root Bridge بناءً على أقل Bridge ID (الـ Priority + الـ MAC).<br>
    القيمة الافتراضية للـ Priority في كل سويتشات سيسكو هي 32768. لو أضاف مهندس سويتشاً جديداً له ماك أدريس أقل، قد يتحول دون قصد إلى Root Bridge ويجبر الترافيك على المرور من خلاله. استوديو الـ STP في NetFault يتيح للمهندس بنقرة واحدة ضبط الـ Priority إلى <strong>4096</strong> (Root أساسي) أو <strong>8192</strong> (Secondary Root) مباشرة من المتصفح مع التحقق الفوري عبر <code>show spanning-tree</code>.
  </div>
</div>

<div class="box-question">
  <div class="q-title">س6: كيف يفرق النظام بين منفذ الـ Access ومنفذ الـ Trunk في استوديو الـ VLAN؟</div>
  <div class="q-ans">
    <strong>الإجابة:</strong> منفذ الـ <strong>Access</strong> ينقل ترافيك فلان واحدة فقط ويكون متصلاً بأجهزة المستخدمين (PCs). بينما منفذ الـ <strong>Trunk</strong> يربط بين سويتش وسويتش آخر أو سويتش وراوتر، وينقل ترافيك عدة فلانات مع إضافة 802.1Q Tag برقم الـ VLAN. في استوديو الـ VLAN يقوم نظامنا ببرمجة أوامر <code>switchport mode access</code> أو <code>switchport mode trunk</code> تلقائياً دون أي أخطاء طرفية.
  </div>
</div>

<div class="page-break"></div>

<h2>4.3 أسئلة قواعد البيانات وضمان الجودة (Database & Quality Assurance)</h2>

<div class="box-question">
  <div class="q-title">س7: لماذا اخترتم قاعدة بيانات SQLite3 وفضلتموها على PostgreSQL أو MySQL؟</div>
  <div class="q-ans">
    <strong>الإجابة:</strong> لثلاثة أسباب رئيسية: <strong>أولاً:</strong> خفة الوزن وسهولة النشر المباشر (Zero-Configuration Serverless). <strong>ثانياً:</strong> تفعيل وضع <strong>WAL Mode (Write-Ahead Logging)</strong> الذي يتيح القراءة المتزامنة دون حجب الكتابة، مما سمح لعمليات الفحص الدوري بكتابة المقاييس في نفس اللحظة التي يقرأ فيها خادم الويب بيانات الشاشة. <strong>وثانياً:</strong> سرعة الاستجابة الخارقة لقاعدة البيانات المحلية بزمن استعلام يقل عن 1 مللي ثانية.
  </div>
</div>

<div class="box-question">
  <div class="q-title">س8: كيف أثبتم عملياً خلو النظام من الأخطاء وثباته (Testing & Quality Assurance)؟</div>
  <div class="q-ans">
    <strong>الإجابة:</strong> تم بناء حزمة اختبارات برمجية آلية متكاملة تضم <strong>69 اختباراً شاملاً (Automated Tests)</strong> باستخدام <code>pytest</code> تغطي:
    <ul>
      <li>اختبارات خوارزميات الـ RCA وعزل الأعطال الشجرية بنسبة نجاح 100%.</li>
      <li>اختبارات الأقفال البرمجية وحالات التنافس (Race Conditions) تحت ضغط 50 طلباً متزامناً.</li>
      <li>اختبارات تكاملية تحاكي استجابات راوترات سيسكو الحقيقية وأجهزة الـ VPCS.</li>
      <li>كافة الاختبارات مجازة وناجحة بنسبة 100% وموثقة في التقرير النهائي.</li>
    </ul>
  </div>
</div>

<div class="page-break"></div>

<!-- ========================================== -->
<!-- الباب الخامس: سيناريو العرض العملي الحي     -->
<!-- ========================================== -->
<h1>الباب الخامس: سيناريو العرض العملي الحي (Live Demo Script)</h1>
<p>
  العرض العملي الحي هو اللحظة التي تُظهر فيها للممتحنين أن نظامك يعمل على عتاد سيسكو حقيقي بكفاءة وليس مجرد أشكال وواجهات وهمية. اتبع هذا السيناريو المدروس بدقة:
</p>

<h2>5.1 خطوات الديمو خطوة بخطوة (الـ 3 دقائق الذهبية)</h2>
<ol>
  <li>
    <strong>الخطوة الأولى: عرض التوبولوجي الحية (The Live Canvas):</strong><br>
    افتح متصفح الويب على الرابط <code>http://localhost:8000</code>. اشرح لهم الخريطة التفاعلية: "يا دكتور، هذه توبولوجي مؤسسية كاملة تضم راوترات سيسكو وسويتشات وأجهزة كمبيوتر، كلها بلون أخضر وحالتها Online ومحدثة لحظياً عبر المزامنة مع GNS3."
  </li>
  <li>
    <strong>الخطوة الثانية: تنفيذ أمر كونسول تشخيصي بدون تصادم (Diagnostic CLI):</strong><br>
    انقر على أي سويتش، وافتح تبويب الـ CLI واضغط على زر <code>show ip route</code> أو <code>show vlan-switch brief</code>. اشرح لهم سرعة الاستجابة وكيف يمر الأمر عبر حماية الـ Mutex Lock دون أي تجميد للطرفية.
  </li>
  <li>
    <strong>الخطوة الثالثة: لحظة الإبهار — محاكاة عطل حي وعزل السبب الجذري (RCA Demo):</strong><br>
    أمام أعين الدكاترة، اذهب إلى محاكي GNS3 أو من لوحة التحكم وقم بفصل كابل يربط السويتش الرئيسي بالراوتر.<br>
    خلال <strong>أقل من 3 ثوانٍ</strong> ستلاحظ:
    <ul>
      <li>يتحول لون الرابط المنقطع فوراً إلى اللون <strong>الأحمر الوامض</strong> على الشاشة.</li>
      <li>تظهر بطاقة إنذار فورية باللون الأحمر بعنوان: <strong>ROOT CAUSE IDENTIFIED</strong> تحدد اسم البورت والسلك المقطوع بالمللي ثانية.</li>
      <li>الأجهزة التابعة تظل صامتة ولا ترسل إنذارات زائفة، مما يثبت نجاح خوارزمية الـ RCA أمام الدكاترة بالدليل القاطع.</li>
    </ul>
  </li>
  <li>
    <strong>الخطوة الرابعة: استوديو الإعدادات السريعة (Configuration Studio):</strong><br>
    افتح استوديو الـ VLAN وأنشئ فلان برقم 100 باسم <code>STUDENTS</code>، وبكبسة زر واحدة سيظهر إشعار النجاح، وسيتم قراءة جدول السويتش الفعلي لتأكيد ظهور الفلان الجديدة على الهاردوير فوراً.
  </li>
</ol>

<h2>5.2 خطة الطوارئ في حال حدوث أي طارئ فني (Troubleshooting Plan)</h2>
<div class="box box-warning">
  <ul>
    <li><strong>لو انقطع الاتصال بـ GNS3 فجأة:</strong> لا ترتبك، اضغط على زر <code>Sync with GNS3</code> بالأعلى؛ السيرفر مصمم لإعادة الاتصال التلقائي بمحرك GNS3 عبر REST API خلال ثانيتين دون الحاجة لإعادة تشغيل النظام.</li>
    <li><strong>لو ظهر إشعار "Device is busy":</strong> ابتسم واشرح للدكتور بفخر: "يا دكتور، هذه ميزة نظام الأقفال التي شرحناها قبل قليل؛ النظام يقوم حالياً بفحص دوري في الخلفية وحمى الكونسول من التصادم وسيستقبل الأمر في الثواني القادمة تلقائياً!"، فتتحول المشكلة العابرة إلى دليل عبقرية برمجية لصالحك.</li>
  </ul>
</div>

<div class="page-break"></div>

<!-- ========================================== -->
<!-- الباب السادس: نموذج العمل التجاري BMC      -->
<!-- ========================================== -->
<h1>الباب السادس: نموذج العمل التجاري المرتب 1 إلى 9 (Business Model Canvas)</h1>
<p>
  تطلب لجان التحكيم في مشاريع تخرج علوم الحاسب وهندسة البرمجيات إثبات الجدوى الاقتصادية وإمكانية تحويل المشروع من مجرد فكرة معملية إلى منتج تجاري مستدام. فيما يلي تفصيل <strong>الأبعاد الاستراتيجية التسعة مرتبة بالتسلسل المنطقي 1 إلى 9</strong>:
</p>

<!-- مصفوفة الأبعاد التسعة مرتبة 1 إلى 9 (3 صفوف × 3 أعمدة) -->
<div style="background: #ffffff; border: 1.5px solid #cbd5e1; border-radius: 8px; padding: 8px; margin: 8px 0 10px 0; box-shadow: 0 2px 5px rgba(0,0,0,0.04);">
  <table style="width: 100%; border-collapse: separate; border-spacing: 5px; margin: 0; font-size: 7.6pt; line-height: 1.35;">
    <tbody>
      <!-- ROW 1: 1, 2, 3 -->
      <tr>
        <!-- 1. Value Proposition -->
        <td style="width: 33.33%; vertical-align: top; background: #f0f9ff; border: 1.5px solid #0284c7; border-radius: 6px; padding: 6px 7px;">
          <div style="background: #0284c7; color: white; padding: 3px 6px; border-radius: 4px; font-weight: 700; font-size: 8pt; margin-bottom: 4px;">
            1. القيمة المضافة (Value Proposition)
          </div>
          <strong style="color: #0369a1;">• منصة مجانية مفتوحة النواة:</strong> بديل حر لبرامج المراقبة المكلفة ($5000+).<br>
          <strong style="color: #0369a1;">• كشف الأعطال في أقل من 5 ثوانٍ:</strong> عزل دقيق للسبب الجذري بنسبة 100% ومنع طوفان الإنذارات الزائفة.<br>
          <strong style="color: #0369a1;">• صفر تصادم للأوامر:</strong> حماية الكونسول التسلسلي من الانهيار وتجميد الطرفية.<br>
          <strong style="color: #0369a1;">• استوديوهات تحكم سيسكو:</strong> برمجة VLAN و STP و OSPF و DHCP دون أخطاء كتابية وتقليل زمن الإصلاح بنسبة 70%.<br>
          <strong style="color: #0369a1;">• جسر حي مع GNS3:</strong> مزامنة حية ثنائية الاتجاه بين المحاكاة وبيئة الـ NOC.
        </td>

        <!-- 2. Customer Segments -->
        <td style="width: 33.33%; vertical-align: top; background: #f8fafc; border: 1.5px solid #cbd5e1; border-radius: 6px; padding: 6px 7px;">
          <div style="background: #1e3a8a; color: white; padding: 3px 6px; border-radius: 4px; font-weight: 700; font-size: 8pt; margin-bottom: 4px;">
            2. شرائح العملاء (Customer Segments)
          </div>
          <strong style="color: #1e3a8a;">• الشركات المتوسطة والناشئة:</strong> أقسام الـ IT التي تبحث عن نظام مراقبة عالي الجودة بدون تكلفة تراخيص ضخمة.<br>
          <strong style="color: #1e3a8a;">• مزودو خدمات الإنترنت (ISPs &amp; MSPs):</strong> إدارة ومراقبة شبكات العملاء المتعددة.<br>
          <strong style="color: #1e3a8a;">• كليات ومعاهد الحاسب:</strong> تدريب الطلاب عملياً على شبكات سيسكو.<br>
          <strong style="color: #1e3a8a;">• مهندسو الشبكات والشهادات:</strong> المتدربون لاختبارات سيسكو (CCNA / CCNP / CCIE).
        </td>

        <!-- 3. Customer Relationships -->
        <td style="width: 33.33%; vertical-align: top; background: #ffffff; border: 1.5px solid #cbd5e1; border-radius: 6px; padding: 6px 7px;">
          <div style="background: #0369a1; color: white; padding: 3px 6px; border-radius: 4px; font-weight: 700; font-size: 8pt; margin-bottom: 4px;">
            3. العلاقة مع العملاء (Customer Relationships)
          </div>
          <strong style="color: #0369a1;">• المجتمع المفتوح:</strong> دعم تقني ومناقشات عبر GitHub وسيرفر Discord.<br>
          <strong style="color: #0369a1;">• الخدمة الذاتية (Self-Service):</strong> نشر فوري بضغطة زر عبر حاويات Docker Hub.<br>
          <strong style="color: #0369a1;">• الدعم المؤسسي المتخصص:</strong> عقود دعم فني مدفوعة (Enterprise SLA) للشركات.<br>
          <strong style="color: #0369a1;">• الابتكار المشترك:</strong> تصويت مجتمعي على الميزات الإضافية وتطوير الموديولات.
        </td>
      </tr>

      <!-- ROW 2: 4, 5, 6 -->
      <tr>
        <!-- 4. Channels -->
        <td style="width: 33.33%; vertical-align: top; background: #ffffff; border: 1.5px solid #cbd5e1; border-radius: 6px; padding: 6px 7px;">
          <div style="background: #334155; color: white; padding: 3px 6px; border-radius: 4px; font-weight: 700; font-size: 8pt; margin-bottom: 4px;">
            4. قنوات التوزيع (Channels)
          </div>
          <strong style="color: #334155;">• المستودعات الرسمية:</strong> GitHub وحزم Python (pip) ومكتبة Docker Hub.<br>
          <strong style="color: #334155;">• البوابة الإلكترونية:</strong> تجربة حية تفاعلية سحابية (Live Web Demo).<br>
          <strong style="color: #334155;">• المؤتمرات والمعارض:</strong> معارض Cisco Live ومؤتمرات أبحاث IEEE.<br>
          <strong style="color: #334155;">• التواصل المباشر:</strong> ندوات تقنية لمديري تكنولوجيا المعلومات بالشركات.
        </td>

        <!-- 5. Revenue Streams -->
        <td style="width: 33.33%; vertical-align: top; background: #f0fdf4; border: 1.5px solid #16a34a; border-radius: 6px; padding: 6px 7px;">
          <div style="background: #16a34a; color: white; padding: 3px 6px; border-radius: 4px; font-weight: 700; font-size: 8pt; margin-bottom: 4px;">
            5. مصادر الإيرادات والعائد (Revenue Streams)
          </div>
          <strong style="color: #166534;">• نموذج النواة المفتوحة (Open-Core):</strong> النظام مجاني 100%، بينما تُباع ميزات Enterprise باشتراك سنوي.<br>
          <strong style="color: #166534;">• عقود الدعم الفني (Enterprise SLA):</strong> دعم مباشر 24/7 وتخصيص النظام ($1,500 – $4,500 سنوياً).<br>
          <strong style="color: #166534;">• استضافة سحابية مدارة (SaaS):</strong> باقات شهرية للشركات ($49 – $199 شهرياً).<br>
          <strong style="color: #166534;">• التدريب والاستشارات:</strong> ورش عمل معتمدة في أتمتة الشبكات.
        </td>

        <!-- 6. Key Resources -->
        <td style="width: 33.33%; vertical-align: top; background: #ffffff; border: 1.5px solid #cbd5e1; border-radius: 6px; padding: 6px 7px;">
          <div style="background: #0284c7; color: white; padding: 3px 6px; border-radius: 4px; font-weight: 700; font-size: 8pt; margin-bottom: 4px;">
            6. الموارد المتاحة (Key Resources)
          </div>
          <strong style="color: #0284c7;">• الكود البرمجي:</strong> محرك FastAPI، وخوارزميات الـ DAG Graph RCA.<br>
          <strong style="color: #0284c7;">• بيئة الاختبار:</strong> سيرفرات المحاكاة وصور Cisco C3725 / C7200.<br>
          <strong style="color: #0284c7;">• الكفاءات البشرية:</strong> مهندسو برمجيات وشبكات معتمدون (CCNA/CCNP).<br>
          <strong style="color: #0284c7;">• حزمة الاختبارات:</strong> 69 اختبار Pytest آلي لضمان الجودة بنسبة 100%.
        </td>
      </tr>

      <!-- ROW 3: 7, 8, 9 -->
      <tr>
        <!-- 7. Key Activities -->
        <td style="width: 33.33%; vertical-align: top; background: #ffffff; border: 1.5px solid #cbd5e1; border-radius: 6px; padding: 6px 7px;">
          <div style="background: #4338ca; color: white; padding: 3px 6px; border-radius: 4px; font-weight: 700; font-size: 8pt; margin-bottom: 4px;">
            7. الأنشطة الرئيسية (Key Activities)
          </div>
          <strong style="color: #4338ca;">• التطوير المستمر:</strong> تحسين محرك الفحص غير المتزامن وخوارزمية الـ RCA.<br>
          <strong style="color: #4338ca;">• اختبارات التوافق:</strong> فحص استجابات عتاد سيسكو (C3725 / C7200) والـ VPCS.<br>
          <strong style="color: #4338ca;">• الأمان والتحقق:</strong> فلترة الأوامر ومنع الأوامر التدميرية وتأمين قفل الـ Mutex.<br>
          <strong style="color: #4338ca;">• التوثيق المجتمعي:</strong> تحديث الأدلة الفنية ومساعدة المطورين.
        </td>

        <!-- 8. Key Partners -->
        <td style="width: 33.33%; vertical-align: top; background: #f8fafc; border: 1.5px solid #cbd5e1; border-radius: 6px; padding: 6px 7px;">
          <div style="background: #1e3a8a; color: white; padding: 3px 6px; border-radius: 4px; font-weight: 700; font-size: 8pt; margin-bottom: 4px;">
            8. الشركاء والجهات الراعية (Key Partners)
          </div>
          <strong style="color: #1e3a8a;">• محاكيات الشبكات:</strong> مجتمع GNS3 ومطورو منصة EVE-NG.<br>
          <strong style="color: #1e3a8a;">• مصنعو العتاد:</strong> برنامج شركاء حلول سيسكو (Cisco Solution Partner).<br>
          <strong style="color: #1e3a8a;">• الجامعات والأكاديميات:</strong> كليات الحاسبات ومعامل الشبكات.<br>
          <strong style="color: #1e3a8a;">• الرعاة السحابيون:</strong> منح المصادر المفتوحة من Linux Foundation و DigitalOcean.
        </td>

        <!-- 9. Cost Structure -->
        <td style="width: 33.33%; vertical-align: top; background: #fef2f2; border: 1.5px solid #ef4444; border-radius: 6px; padding: 6px 7px;">
          <div style="background: #b91c1c; color: white; padding: 3px 6px; border-radius: 4px; font-weight: 700; font-size: 8pt; margin-bottom: 4px;">
            9. هيكل التكاليف (Cost Structure)
          </div>
          <strong style="color: #991b1b;">• البحث والتطوير (R&amp;D):</strong> تكاليف تطوير وصيانة برمجيات الباك إند والفرونت إند.<br>
          <strong style="color: #991b1b;">• استضافة السيرفرات السحابية:</strong> خوادم تشغيل الديمو وبيئات الـ CI/CD.<br>
          <strong style="color: #991b1b;">• عتاد وسيرفرات المحاكاة:</strong> سيرفرات عالية الذاكرة لتشغيل سيناريوهات سيسكو.<br>
          <strong style="color: #991b1b;">• التراخيص القانونية:</strong> الامتثال لتراخيص المصادر المفتوحة وحجز النطاقات.
        </td>
      </tr>
    </tbody>
  </table>
</div>

<div class="box-question">
  <div class="q-title">سؤال المناقشة الحاسم: "كيف ستحققون أرباحاً وتنافسون برامج ضخمة مثل SolarWinds بمليارات الدولارات؟"</div>
  <div class="q-ans">
    <strong>الإجابة المفحمة:</strong><br>
    "يا دكتور، في عالم البرمجيات الحديث، أنجح الشركات مثل Red Hat و Elastic و GitLab لا تبيع برامج مغلقة، بل تعتمد نموذج <strong>Open-Core &amp; Product-Led Growth (PLG)</strong>.<br>
    الأنظمة القديمة مثل SolarWinds تفرض رسوماً تعجيزية وتراخيص لكل منفذ، مما يمنع الشركات الناشئة والجامعات من استخدامها. نحن نوفر النواة الأساسية مفتوحة ومجانية تماماً لضمان سرعة الانتشار والتبني الواسع بين مهندسي الشبكات، ونحقق العوائد المالية من 4 مسارات مضمونة:<br>
    1. <strong>عقود الدعم الفني المؤسسي (Enterprise SLA):</strong> دعم مباشر 24/7 للشركات الكبرى.<br>
    2. <strong>الاشتراك السحابي المدار (Managed SaaS):</strong> استضافة سحابية جاهزة للمراقبة دون حاجة لتثبيت خوادم محلية.<br>
    3. <strong>رخص الإضافات المؤسسية (Enterprise Add-ons):</strong> ميزات متقدمة مثل الربط مع Active Directory / LDAP والتقارير التنفيذية المخصصة.<br>
    4. <strong>التدريب والاستشارات الفنية:</strong> دورات تدريبية متخصصة في أتمتة الشبكات بالـ Python لمهندسي الشركات."
  </div>
</div>

<div class="box box-success" style="text-align: center; margin-top: 25px;">
  <strong>خاتمة وبالتوفيق والنجاح الباهر:</strong><br>
  ثقتكم بأنفسكم، وتمكنكم من مصطلحات مشروعكم، وهدوءكم أمام الدكاترة هو مفتاحكم للحصول على أعلى درجة (امتياز A+) في مشروع التخرج بإذن الله تعالى.
</div>

</body>
</html>
"""

print(f"Writing Arabic defense guide HTML to: {HTML_PATH}")
with open(HTML_PATH, "w", encoding="utf-8") as f:
    f.write(html_content)

print("Compiling Arabic defense guide to PDF via Chrome Headless...")
chrome_cmd = [
    CHROME_PATH,
    "--headless=new",
    "--disable-gpu",
    "--no-pdf-header-footer",
    f"--print-to-pdf={PDF_PATH}",
    HTML_PATH
]

res = subprocess.run(chrome_cmd, capture_output=True, text=True)
if os.path.exists(PDF_PATH):
    size_mb = os.path.getsize(PDF_PATH) / (1024 * 1024)
    print(f"SUCCESS: Generated Arabic Defense PDF at '{PDF_PATH}' (Size: {size_mb:.2f} MB)")
    try:
        from pypdf import PdfReader
        reader = PdfReader(PDF_PATH)
        print(f"Total Pages in Arabic Defense Guide: {len(reader.pages)}")
    except Exception as e:
        print(f"pypdf check: {e}")
else:
    print(f"Error generating PDF: {res.stderr}")
    sys.exit(1)
