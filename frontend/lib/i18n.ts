// All interface text, in both languages. TypeScript reports any key missing from Arabic.

export const locales = ["en", "ar"] as const;
export type Locale = (typeof locales)[number];

export const isLocale = (value: string): value is Locale =>
  (locales as readonly string[]).includes(value);

export const direction = (locale: Locale) => (locale === "ar" ? "rtl" : "ltr");

// Arabic has six plural forms, English two. Intl.PluralRules says which one a number needs.
type Plural = Partial<Record<Intl.LDMLPluralRule, string>> & { other: string };

export function plural(forms: Plural, n: number, locale: Locale) {
  return (forms[new Intl.PluralRules(locale).select(n)] ?? forms.other).replace("{n}", String(n));
}

const en = {
  appName: "SakanDesk",
  nav: {
    board: "Requests", history: "History", costs: "AI costs", new: "New request", otherLanguage: "العربية", label: "Main",
    import: "Import homes", staff: "Staff", account: "Change password", signOut: "Sign out",
  },
  pages: { label: "Pages", previous: "Previous", next: "Next", range: "{from} to {to} of {total}" },
  search: "Search",
  role: { agent: "Agent", manager: "Manager", admin: "Admin" },
  board: {
    title: "Open requests",
    waiting: { one: "1 home is waiting", other: "{n} homes are waiting" } as Plural,
    noneWaiting: "Every home has a reply",
    filter: "Filter by urgency",
    all: "All",
    search: "Search by home, tenant, building or problem",
    noneFound: "Nothing matches this search. Try fewer words, or only the home number.",
    openTab: "Open", states: "Open or answered", more: "{shown} of {total} floors", part: "Some homes shown",
    empty: "No open requests. New ones appear here as soon as a tenant writes in.",
    done: "Answered",
  },
  urgency: { emergency: "Emergency", high: "High", normal: "Normal", low: "Low" },
  category: {
    cooling: "Cooling", plumbing: "Plumbing", electrical: "Electrical", appliance: "Appliance",
    access: "Doors and access", pest: "Pest control", other: "Other",
  },
  status: {
    new: "Not sorted yet", triaged: "Needs a reply",
    awaiting_approval: "Reply waiting for approval", approved: "Reply approved",
  },
  needsHuman: "Needs personal attention",
  notSorted: "Not sorted yet",
  ticket: {
    back: "All requests", message: "Tenant's message", received: "Received", contact: "Reported by", phone: "Phone", source: "Came from", fromWebsite: "Website", fromStaff: "Staff", history: "History of this request",
    waitingForManager: "Waiting for a manager to approve this reply.", tenant: "Tenant",
    home: "Home {n}", floor: "floor {n}", type: "Type", sort: "Sort this request", sorting: "Sorting…",
    reply: "Reply", drafted: "Drafted reply", status: "Status", noReply: "No reply yet. The draft uses the tenant's lease and the technicians' free times.",
    write: "Write a draft", writing: "Writing the draft…", rewrite: "Write a new draft",
    approve: "Approve reply", approveVisit: "Approve reply and book visit", approving: "Approving…",
    reject: "Reject draft", rejecting: "Rejecting…",
    visit: "Suggested visit", visitBooked: "Booked visit", basedOn: "What the draft is based on",
    approvedNote: "Approved. Copy the reply to the tenant: SakanDesk doesn't send messages yet.",
  },
  steps: {
    get_tenant_and_lease: "Read the tenant's lease", find_free_slots: "Checked technicians' free times",
    propose_visit: "Chose a visit time", submit_reply: "Wrote the reply in both languages",
  },
  form: {
    title: "New request", pick: "Choose the home", pickHelp: "Numbered windows are homes with a tenant.",
    find: "Find the home", findHelp: "Apartment number, tenant or building", none: "No home matches. Try only the apartment number.",
    unit: "Home", change: "Choose another home", message: "What is wrong?",
    hint: "English or Arabic. Between 5 and 2,000 characters.",
    submit: "Save request", saving: "Saving…",
  },
  signIn: {
    title: "Sign in", email: "Email", password: "Password", submit: "Sign in", busy: "Signing in…", demo: "Or try the demo as",
  },
  account: {
    title: "Change password", first: "Choose your own password before you start.", current: "Current password",
    next: "New password", hint: "12 characters or more. A few unrelated words work well.", submit: "Change password", busy: "Changing…",
  },
  staff: {
    title: "Staff", add: "Add a person", people: "People", name: "Name", role: "Role", account: "Account",
    temporary: "Temporary password", submit: "Add person", busy: "Adding…", you: "(you)",
    added: "Added. Give them the temporary password; they choose their own when they sign in.",
    active: "Active", off: "Switched off", switchOff: "Switch off", switchOn: "Switch on", saving: "Saving…", saved: "Saved",
    saveRole: "Save role", reset: "New password", can: {
      agent: "Handles requests and writes drafts",
      manager: "Also approves replies, and sees history and costs",
      admin: "Also imports data and manages staff",
    },
  },
  history: {
    title: "Who did what, and when", help: "Nobody can change or delete these entries, not even an admin.",
    search: "Search by person", action: "Action", all: "All actions", when: "When", who: "Who", what: "What", home: "Home",
    empty: "Nothing here yet.", tenant: "Tenant, from the website", automatic: "Automatic",
    actions: {
      signed_in: "Signed in", sign_in_failed: "Entered a wrong password", signed_out: "Signed out",
      password_changed: "Changed their password", request_received: "Sent a request", request_sorted: "Sorted the request",
      draft_written: "Wrote a draft", draft_approved: "Approved the reply", draft_rejected: "Rejected the draft",
      data_imported: "Imported data", staff_added: "Added a person", staff_changed: "Changed an account",
      password_reset: "Set a new password",
    },
    detail: {
      imported: "Imported {new_homes} homes and {new_leases} leases", added: "Added {person} as {role}",
      role: "Changed {person}'s role to {role}", off: "Switched off {person}'s account", on: "Switched on {person}'s account",
      reset: "Set a new password for {person}", paused: "Entered a wrong password; account paused for 15 minutes",
    },
  },
  import: {
    title: "Import homes and tenants", help: "Bring in the list from the system you use today.",
    steps: [
      ["Fill in the template", "One row for each home"], ["Check the file", "Nothing is saved yet"],
      ["Save", "All rows are saved, or none"],
    ],
    excel: "Excel template", csv: "CSV template", choose: "Choose a file", another: "Choose another file",
    types: "Excel, CSV or JSON, up to 4 MB", checking: "Checking the file…", ready: "The file is ready to save",
    save: "Save {n} rows", saving: "Saving…", saved: "Saved",
    counts: { new_buildings: "New buildings", new_homes: "New homes", new_leases: "New leases", updated_leases: "Updated leases" },
    correct: { one: "1 row needs a correction", other: "{n} rows need a correction" } as Plural,
    correctHelp: "Correct them in your file and choose it again. Nothing has been saved.",
    row: "Row", column: "Column", problem: "What to correct", tooBig: "The file is larger than 4 MB",
    problems: {} as Record<string, string>,
  },
  report: {
    site: "Your landlord's website", question: "Something broken at home?",
    note: "This page is an example of a property company's website. The request goes straight to the team in SakanDesk.",
    title: "Report a problem", building: "Building", unit: "Apartment", name: "Your name", phone: "Phone (optional)",
    message: "What is wrong?", submit: "Send request", busy: "Sending…",
    danger: "Is anyone in danger? Call 997 for fire or 999 for police first.",
    done: "We have your request", doneText: "Your number is {n}. The team can see it now.", again: "Report something else",
  },
  costs: {
    title: "AI costs", today: "{spent} of {limit} spent today", used: "{n}% of today's limit is used",
    limitHelp: "New AI calls stop at the limit. It resets at midnight UTC.", total: "All calls so far, {n} in total",
    empty: "No Claude calls yet. Add an API key in backend/.env, then open or create a request.",
    task: "Task", model: "Model", calls: "Calls", tokensIn: "Tokens in", tokensOut: "Tokens out",
    cached: "Read from cache", time: "Average time", cost: "Cost",
    purposes: { triage: "Sorting", draft: "Drafting" } as Record<string, string>,
  },
  demo: "Demo mode: simple rules are standing in for Claude until you add an API key.",
  errors: {
    conflict: "This request changed since you opened it. Reload the page and try again.",
    budget: "Today's AI budget is used up. It resets at midnight UTC.",
    ai: "Claude couldn't finish this. Try again in a moment.",
    invalid: "Choose a home and write between 5 and 2,000 characters.",
    offline: "The API isn't answering. Check that the backend is running, then try again.",
    signIn: "The email or password is wrong, or the account is paused for 15 minutes after too many tries.",
    signedOut: "You have been signed out. Sign in again to continue.",
    forbidden: "Your role doesn't allow this. Ask a manager or an admin.",
    passwordLength: "Use between 12 and 128 characters.",
    passwordWrong: "The current password is wrong, or the new one is the same.",
    emailTaken: "Someone already uses this email.",
    staffInvalid: "Check the email, and use a password of 12 characters or more.",
    homeNotFound: "We can't find this home, or something is missing. Check the building, apartment and message.",
    tooMany: "This home has already sent 5 requests today. Please call us.",
    title: "This page couldn't load", retry: "Try again",
    notFound: "This page doesn't exist", home: "Go to requests",
  },
};

export type Dictionary = typeof en;
export type ErrorCode = Exclude<keyof Dictionary["errors"], "title" | "retry" | "notFound" | "home">;

const ar: Dictionary = {
  appName: "سكن ديسك",
  nav: {
    board: "الطلبات", history: "السجل", costs: "التكلفة", new: "طلب جديد", otherLanguage: "English", label: "القائمة الرئيسية",
    import: "استيراد المنازل", staff: "الموظفون", account: "تغيير كلمة المرور", signOut: "تسجيل الخروج",
  },
  pages: { label: "الصفحات", previous: "السابق", next: "التالي", range: "{from} إلى {to} من {total}" },
  search: "بحث",
  role: { agent: "موظف خدمة", manager: "مدير", admin: "مسؤول النظام" },
  board: {
    title: "الطلبات المفتوحة",
    waiting: {
      one: "منزل واحد بانتظار الرد", two: "منزلان بانتظار الرد", few: "{n} منازل بانتظار الرد",
      many: "{n} منزلاً بانتظار الرد", other: "{n} منزل بانتظار الرد",
    },
    noneWaiting: "تم الرد على جميع المنازل",
    filter: "تصفية حسب الأولوية",
    all: "الكل",
    search: "ابحث بالمنزل أو المستأجر أو المبنى أو المشكلة",
    noneFound: "لا توجد نتائج مطابقة. جرّب كلمات أقل، أو رقم المنزل فقط.",
    openTab: "المفتوحة", states: "المفتوحة أو المُجابة", more: "{shown} من {total} طابقاً", part: "بعض المنازل فقط",
    empty: "لا توجد طلبات مفتوحة. تظهر الطلبات الجديدة هنا فور وصولها.",
    done: "تم الرد عليها",
  },
  urgency: { emergency: "طارئ", high: "عاجل", normal: "عادي", low: "منخفض" },
  category: {
    cooling: "التكييف", plumbing: "السباكة", electrical: "الكهرباء", appliance: "الأجهزة المنزلية",
    access: "الأبواب والدخول", pest: "مكافحة الحشرات", other: "أخرى",
  },
  status: {
    new: "لم يُصنَّف بعد", triaged: "بحاجة إلى رد",
    awaiting_approval: "الرد بانتظار الموافقة", approved: "تمت الموافقة على الرد",
  },
  needsHuman: "يحتاج إلى متابعة شخصية",
  notSorted: "لم يُصنَّف بعد",
  ticket: {
    back: "كل الطلبات", message: "رسالة المستأجر", received: "وقت الاستلام", contact: "مُقدّم الطلب", phone: "الهاتف", source: "مصدر الطلب", fromWebsite: "الموقع", fromStaff: "الموظفون", history: "سجل هذا الطلب",
    waitingForManager: "بانتظار موافقة المدير على هذا الرد.", tenant: "المستأجر",
    home: "المنزل {n}", floor: "الطابق {n}", type: "النوع", sort: "تصنيف الطلب", sorting: "جارٍ التصنيف…",
    reply: "الرد", drafted: "مسودة الرد", status: "الحالة", noReply: "لا يوجد رد بعد. تعتمد المسودة على عقد الإيجار والأوقات المتاحة للفنيين.",
    write: "كتابة مسودة", writing: "جارٍ كتابة المسودة…", rewrite: "كتابة مسودة جديدة",
    approve: "الموافقة على الرد", approveVisit: "الموافقة على الرد وحجز الزيارة", approving: "جارٍ الحفظ…",
    reject: "رفض المسودة", rejecting: "جارٍ الرفض…",
    visit: "الزيارة المقترحة", visitBooked: "الزيارة المحجوزة", basedOn: "على ماذا تعتمد المسودة",
    approvedNote: "تمت الموافقة. انسخ الرد وأرسله إلى المستأجر، فسكن ديسك لا يرسل الرسائل بعد.",
  },
  steps: {
    get_tenant_and_lease: "قراءة عقد الإيجار", find_free_slots: "مراجعة الأوقات المتاحة للفنيين",
    propose_visit: "اختيار موعد الزيارة", submit_reply: "كتابة الرد باللغتين",
  },
  form: {
    title: "طلب جديد", pick: "اختر المنزل", pickHelp: "النوافذ المرقمة هي منازل فيها مستأجر.",
    find: "ابحث عن المنزل", findHelp: "رقم الشقة أو اسم المستأجر أو المبنى", none: "لا يوجد منزل مطابق. جرّب رقم الشقة فقط.",
    unit: "المنزل", change: "اختيار منزل آخر", message: "ما المشكلة؟",
    hint: "بالعربية أو الإنجليزية، من 5 إلى 2000 حرف.",
    submit: "حفظ الطلب", saving: "جارٍ الحفظ…",
  },
  signIn: {
    title: "تسجيل الدخول", email: "البريد الإلكتروني", password: "كلمة المرور", submit: "تسجيل الدخول", busy: "جارٍ تسجيل الدخول…",
    demo: "أو جرّب النسخة التجريبية باسم",
  },
  account: {
    title: "تغيير كلمة المرور", first: "اختر كلمة مرور خاصة بك قبل أن تبدأ.", current: "كلمة المرور الحالية",
    next: "كلمة المرور الجديدة", hint: "12 حرفاً أو أكثر. يمكنك استخدام عدة كلمات لا علاقة بينها.", submit: "تغيير كلمة المرور", busy: "جارٍ التغيير…",
  },
  staff: {
    title: "الموظفون", add: "إضافة موظف", people: "قائمة الموظفين", name: "الاسم", role: "الدور", account: "الحساب",
    temporary: "كلمة مرور مؤقتة", submit: "إضافة", busy: "جارٍ الإضافة…", you: "(أنت)",
    added: "تمت الإضافة. أعطِ الموظف كلمة المرور المؤقتة، وسيختار كلمته الخاصة عند تسجيل الدخول.",
    active: "نشط", off: "متوقف", switchOff: "إيقاف", switchOn: "تفعيل", saving: "جارٍ الحفظ…", saved: "تم الحفظ",
    saveRole: "حفظ الدور", reset: "كلمة مرور جديدة", can: {
      agent: "يتعامل مع الطلبات ويكتب المسودات",
      manager: "يوافق أيضاً على الردود ويطّلع على السجل والتكلفة",
      admin: "يستورد أيضاً البيانات ويدير الموظفين",
    },
  },
  history: {
    title: "من فعل ماذا، ومتى", help: "لا يمكن لأحد تغيير هذا السجل أو حذفه، حتى مسؤول النظام.",
    search: "ابحث باسم الشخص", action: "الإجراء", all: "كل الإجراءات", when: "الوقت", who: "الشخص", what: "الإجراء", home: "المنزل",
    empty: "لا يوجد شيء هنا بعد.", tenant: "المستأجر، من الموقع", automatic: "تلقائي",
    actions: {
      signed_in: "تسجيل دخول", sign_in_failed: "إدخال كلمة مرور خاطئة", signed_out: "تسجيل خروج",
      password_changed: "تغيير كلمة المرور", request_received: "إرسال طلب", request_sorted: "تصنيف الطلب",
      draft_written: "كتابة مسودة", draft_approved: "الموافقة على الرد", draft_rejected: "رفض المسودة",
      data_imported: "استيراد بيانات", staff_added: "إضافة موظف", staff_changed: "تعديل حساب",
      password_reset: "تعيين كلمة مرور جديدة",
    },
    detail: {
      imported: "استيراد {new_homes} من المنازل و{new_leases} من عقود الإيجار", added: "إضافة {person} بدور {role}",
      role: "تغيير دور {person} إلى {role}", off: "إيقاف حساب {person}", on: "تفعيل حساب {person}",
      reset: "تعيين كلمة مرور جديدة لـ {person}", paused: "إدخال كلمة مرور خاطئة، وتوقف الحساب 15 دقيقة",
    },
  },
  import: {
    title: "استيراد المنازل والمستأجرين", help: "أضف القائمة من النظام الذي تستخدمه اليوم.",
    steps: [["املأ النموذج", "صف واحد لكل منزل"], ["افحص الملف", "لا يُحفظ شيء بعد"], ["احفظ", "تُحفظ كل الصفوف أو لا يُحفظ شيء"]],
    excel: "نموذج Excel", csv: "نموذج CSV", choose: "اختيار ملف", another: "اختيار ملف آخر",
    types: "Excel أو CSV أو JSON، حتى 4 ميغابايت", checking: "جارٍ فحص الملف…", ready: "الملف جاهز للحفظ",
    save: "حفظ الصفوف ({n})", saving: "جارٍ الحفظ…", saved: "تم الحفظ",
    counts: { new_buildings: "مبانٍ جديدة", new_homes: "منازل جديدة", new_leases: "عقود جديدة", updated_leases: "عقود محدّثة" },
    correct: {
      one: "صف واحد يحتاج إلى تصحيح", two: "صفان يحتاجان إلى تصحيح", few: "{n} صفوف تحتاج إلى تصحيح",
      many: "{n} صفاً يحتاج إلى تصحيح", other: "{n} صف يحتاج إلى تصحيح",
    },
    correctHelp: "صحّحها في ملفك ثم اختره مرة أخرى. لم يُحفظ شيء.",
    row: "الصف", column: "العمود", problem: "ما يجب تصحيحه", tooBig: "حجم الملف أكبر من 4 ميغابايت",
    problems: {
      "Fill in all tenant columns, or leave all of them empty": "املأ كل أعمدة المستأجر أو اتركها كلها فارغة",
      "The lease ends before it starts": "ينتهي العقد قبل أن يبدأ",
      "This home is in the file twice": "هذا المنزل مكرر في الملف",
      "This home already has another lease in these dates": "لهذا المنزل عقد آخر في هذه التواريخ",
      "Write dates as 2026-01-31 or 31/01/2026": "اكتب التاريخ بالشكل 2026-01-31 أو 31/01/2026",
      "Fill in this column": "املأ هذا العمود",
      "Write a whole number": "اكتب رقماً صحيحاً",
      "Write en or ar": "اكتب en أو ar",
      "This number is too small": "هذا الرقم صغير جداً",
      "This number is too large": "هذا الرقم كبير جداً",
      "This text is too long": "هذا النص طويل جداً",
      "The file has no rows": "الملف لا يحتوي على صفوف",
      "Use an Excel (.xlsx), CSV or JSON file": "استخدم ملف Excel ‏(.xlsx) أو CSV أو JSON",
      "This file is damaged or isn't saved as UTF-8 text": "الملف تالف أو غير محفوظ بترميز UTF-8",
    },
  },
  report: {
    site: "موقع شركة العقارات", question: "هل تعطّل شيء في منزلك؟",
    note: "هذه الصفحة مثال على موقع شركة عقارات. يصل الطلب مباشرة إلى الفريق في سكن ديسك.",
    title: "الإبلاغ عن مشكلة", building: "المبنى", unit: "الشقة", name: "الاسم", phone: "الهاتف (اختياري)",
    message: "ما المشكلة؟", submit: "إرسال الطلب", busy: "جارٍ الإرسال…",
    danger: "هل هناك خطر على أحد؟ اتصل أولاً بالرقم 997 للحريق أو 999 للشرطة.",
    done: "وصلنا طلبك", doneText: "رقم طلبك هو {n}، ويمكن للفريق رؤيته الآن.", again: "الإبلاغ عن مشكلة أخرى",
  },
  costs: {
    title: "تكلفة الذكاء الاصطناعي", today: "تم إنفاق {spent} من {limit} اليوم", used: "تم استخدام {n}% من حد اليوم",
    limitHelp: "تتوقف الاستدعاءات الجديدة عند بلوغ الحد، ويتجدد عند منتصف الليل بالتوقيت العالمي.", total: "كل الاستدعاءات حتى الآن، بإجمالي {n}",
    empty: "لا توجد استدعاءات لكلود بعد. أضف مفتاح API في الملف backend/.env ثم أنشئ طلباً.",
    task: "المهمة", model: "النموذج", calls: "الاستدعاءات", tokensIn: "الرموز الداخلة", tokensOut: "الرموز الخارجة",
    cached: "من الذاكرة المؤقتة", time: "متوسط الوقت", cost: "التكلفة",
    purposes: { triage: "التصنيف", draft: "كتابة الرد" },
  },
  demo: "وضع تجريبي: قواعد بسيطة تعمل بدلاً من كلود إلى أن تضيف مفتاح API.",
  errors: {
    conflict: "تغيّر هذا الطلب منذ أن فتحته. أعد تحميل الصفحة وحاول مرة أخرى.",
    budget: "نفدت ميزانية الذكاء الاصطناعي لهذا اليوم، وتتجدد عند منتصف الليل بالتوقيت العالمي.",
    ai: "لم يتمكن كلود من إكمال المهمة. حاول مرة أخرى بعد قليل.",
    invalid: "اختر المنزل واكتب من 5 إلى 2000 حرف.",
    offline: "الخادم لا يستجيب. تأكد من تشغيله ثم حاول مرة أخرى.",
    signIn: "البريد الإلكتروني أو كلمة المرور غير صحيحة، أو أن الحساب متوقف 15 دقيقة بسبب كثرة المحاولات.",
    signedOut: "تم تسجيل خروجك. سجّل الدخول مرة أخرى للمتابعة.",
    forbidden: "دورك لا يسمح بهذا الإجراء. اطلب من المدير أو مسؤول النظام.",
    passwordLength: "استخدم من 12 إلى 128 حرفاً.",
    passwordWrong: "كلمة المرور الحالية غير صحيحة، أو أن الجديدة مطابقة لها.",
    emailTaken: "هذا البريد الإلكتروني مستخدم بالفعل.",
    staffInvalid: "تحقق من البريد الإلكتروني، واستخدم كلمة مرور من 12 حرفاً أو أكثر.",
    homeNotFound: "لم نجد هذا المنزل أو أن هناك بيانات ناقصة. تحقق من المبنى والشقة والرسالة.",
    tooMany: "أرسل هذا المنزل 5 طلبات اليوم. يرجى الاتصال بنا.",
    title: "تعذّر تحميل الصفحة", retry: "حاول مرة أخرى",
    notFound: "هذه الصفحة غير موجودة", home: "الذهاب إلى الطلبات",
  },
};

export const dictionaries: Record<Locale, Dictionary> = { en, ar };

// Dubai time everywhere. "nu-latn" keeps digits as 1, 2, 3 so they match the unit numbers.
export function formatDate(value: string, locale: Locale) {
  return new Intl.DateTimeFormat(locale === "ar" ? "ar-AE-u-nu-latn" : "en-GB", {
    weekday: "short", day: "numeric", month: "short", hour: "2-digit", minute: "2-digit",
    timeZone: "Asia/Dubai",
  }).format(new Date(value));
}

/** The parts of a date that the visit card shows separately. */
export function dateParts(value: string, locale: Locale) {
  const part = (options: Intl.DateTimeFormatOptions) =>
    new Intl.DateTimeFormat(locale === "ar" ? "ar-AE-u-nu-latn" : "en-GB", { ...options, timeZone: "Asia/Dubai" }).format(new Date(value));
  return {
    weekday: part({ weekday: "short" }), day: part({ day: "numeric" }), month: part({ month: "short" }),
    time: part({ hour: "2-digit", minute: "2-digit", hour12: false }),
  };
}

/** Put values into a sentence: fill("Home {n}", { n: 504 }). */
export const fill = (sentence: string, values: Record<string, unknown>) =>
  sentence.replace(/\{(\w+)\}/g, (whole, key) => (key in values ? String(values[key]) : whole));

export const nameOf = (building: { name_en: string; name_ar: string }, locale: Locale) =>
  locale === "ar" ? building.name_ar : building.name_en;
