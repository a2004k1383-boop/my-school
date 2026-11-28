/**
 * Mock data for the role dashboards.
 * Everything here is fake content until the real API phases (F-003…F-010) land.
 */

export interface Child {
  name: string
  grade: string
}

export interface Assignment {
  id: string
  title: string
  subject: string
  due: string
  done: boolean
}

export interface Grade {
  id: string
  subject: string
  score: number
}

export interface Announcement {
  id: string
  title: string
  date: string
  unread: boolean
}

export interface Lesson {
  id: string
  slot: string
  subject: string
  time: string
}

export const parentChild: Child = {
  name: 'سارا احمدی',
  grade: 'چهارم ب',
}

export const parentAssignments: Assignment[] = [
  { id: 'pa-1', title: 'حل تمرین‌های فصل سوم ریاضی', subject: 'ریاضی', due: 'امروز', done: false },
  { id: 'pa-2', title: 'خلاصه‌نویسی درس «چوپان درستکار»', subject: 'فارسی', due: 'فردا', done: true },
  { id: 'pa-3', title: 'کاردستی درباره‌ی منظومه‌ی شمسی', subject: 'علوم', due: 'شنبه', done: false },
]

export const parentGrades: Grade[] = [
  { id: 'pg-1', subject: 'ریاضی', score: 18 },
  { id: 'pg-2', subject: 'علوم', score: 19 },
  { id: 'pg-3', subject: 'فارسی', score: 17 },
]

export const parentAnnouncements: Announcement[] = [
  { id: 'pn-1', title: 'جلسه‌ی اولیا و مربیان، چهارشنبه ساعت ۱۷', date: 'امروز', unread: true },
  { id: 'pn-2', title: 'ثبت‌نام اردوی علمی باغ‌وحش تا یکشنبه', date: 'دیروز', unread: true },
  { id: 'pn-3', title: 'تقویم امتحانات دی‌ماه به‌روزرسانی شد', date: 'سه روز پیش', unread: false },
]

export const studentLessons: Lesson[] = [
  { id: 'sl-1', slot: 'زنگ اول', subject: 'ریاضی', time: '۸:۰۰' },
  { id: 'sl-2', slot: 'زنگ دوم', subject: 'فارسی', time: '۹:۰۰' },
  { id: 'sl-3', slot: 'زنگ سوم', subject: 'علوم', time: '۱۰:۰۰' },
  { id: 'sl-4', slot: 'زنگ چهارم', subject: 'ورزش', time: '۱۱:۰۰' },
]

export const studentAssignments: Assignment[] = [
  { id: 'sa-1', title: 'تمرین‌های ریاضی صفحه‌ی ۴۲', subject: 'ریاضی', due: 'فردا', done: false },
  { id: 'sa-2', title: 'خواندن درس پنجم فارسی', subject: 'فارسی', due: '۲ روز دیگر', done: false },
  { id: 'sa-3', title: 'آماده‌کردن کاردستی علوم', subject: 'علوم', due: 'شنبه', done: true },
]

export const studentAverage = {
  score: 18.25,
  outOf: 20,
  trend: 'نسبت به ماه قبل بهتر شده',
}

export const teacherSentAnnouncements: Announcement[] = [
  { id: 'ta-1', title: 'آزمون علوم، دوشنبه‌ی هفته‌ی آینده', date: 'امروز', unread: false },
  { id: 'ta-2', title: 'یادآوری تحویل تکلیف ریاضی', date: 'دیروز', unread: false },
  { id: 'ta-3', title: 'برنامه‌ی بازدید علمی کلاس چهارم ب', date: 'هفته‌ی گذشته', unread: false },
]
