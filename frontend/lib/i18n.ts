// All interface text, in both languages. TypeScript reports any key missing from Arabic.

export const locales = ["en", "ar"] as const;
export type Locale = (typeof locales)[number];

export const isLocale = (value: string): value is Locale =>
  (locales as readonly string[]).includes(value);

export const direction = (locale: Locale) => (locale === "ar" ? "rtl" : "ltr");

const en = {
  appName: "SakanDesk",
  nav: { board: "Requests", costs: "AI costs", new: "New request", otherLanguage: "العربية", label: "Main" },
  board: {
    title: "Open requests",
    towerHelp: "A lit window is a home waiting for a reply.",
    empty: "No open requests. New ones appear here as soon as a tenant writes in.",
    done: "Answered",
    unit: "Unit",
    floor: "Floor",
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
    back: "All requests", message: "Tenant's message", received: "Received", tenant: "Tenant",
    home: "Home", type: "Type", sort: "Sort this request", sorting: "Sorting…",
    reply: "Reply", noReply: "No reply yet. The draft uses the tenant's lease and the technicians' free times.",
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
    title: "New request", unit: "Home", chooseUnit: "Choose a home", message: "What is wrong?",
    hint: "English or Arabic. Between 5 and 2,000 characters.",
    submit: "Save request", saving: "Saving…",
  },
  costs: {
    title: "AI costs", today: "Spent today", limit: "Daily limit", total: "Spent in total",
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
    title: "This page couldn't load", retry: "Try again",
    notFound: "This page doesn't exist", home: "Go to requests",
  },
};

export type Dictionary = typeof en;

const ar: Dictionary = {
  appName: "سكن ديسك",
  nav: { board: "الطلبات", costs: "تكلفة الذكاء الاصطناعي", new: "طلب جديد", otherLanguage: "English", label: "القائمة الرئيسية" },
  board: {
    title: "الطلبات المفتوحة",
    towerHelp: "النافذة المضيئة تعني منزلاً ينتظر الرد.",
    empty: "لا توجد طلبات مفتوحة. تظهر الطلبات الجديدة هنا فور وصولها.",
    done: "تم الرد عليها",
    unit: "الوحدة",
    floor: "الطابق",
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
    back: "كل الطلبات", message: "رسالة المستأجر", received: "وقت الاستلام", tenant: "المستأجر",
    home: "المنزل", type: "النوع", sort: "تصنيف الطلب", sorting: "جارٍ التصنيف…",
    reply: "الرد", noReply: "لا يوجد رد بعد. تعتمد المسودة على عقد الإيجار والأوقات المتاحة للفنيين.",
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
    title: "طلب جديد", unit: "المنزل", chooseUnit: "اختر المنزل", message: "ما المشكلة؟",
    hint: "بالعربية أو الإنجليزية، من 5 إلى 2000 حرف.",
    submit: "حفظ الطلب", saving: "جارٍ الحفظ…",
  },
  costs: {
    title: "تكلفة الذكاء الاصطناعي", today: "تكلفة اليوم", limit: "الحد اليومي", total: "التكلفة الإجمالية",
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
