export type GradeStatus = 'excellent' | 'good' | 'needs_review'

export type AssignmentStatus =
  | 'not_started'
  | 'in_progress'
  | 'submitted'
  | 'late'
  | 'pending'

export type AttentionKind = 'grades' | 'attendance' | 'assignments'

export interface GradeItem {
  subject: string
  score: number
  max_score: number
  percent: number
  status: GradeStatus
  recorded_at: string
}

export interface AssignmentItem {
  title: string
  subject: string
  due_at: string
  status: AssignmentStatus
  progress: number
}

export interface LessonItem {
  starts_at: string
  subject: string
  teacher: string
  class_name: string
  room: string
  present: number | null
  total: number | null
}

export interface AnnouncementItem {
  title: string
  body: string
  published_at: string
}

export interface PersonRef {
  full_name: string
  class_name: string
  grade_level: number
}

export interface ParentSummary {
  role: 'parent'
  child: PersonRef | null
  stats: {
    average: number | null
    attendance_rate: number | null
    missing_assignments: number
    upcoming_assignments: number
  }
  grades: GradeItem[]
  upcoming: AssignmentItem[]
  announcements: AnnouncementItem[]
}

export interface StudentSummary {
  role: 'student'
  student: PersonRef | null
  stats: {
    average: number | null
    pending_assignments: number
    attendance_rate: number | null
    announcements: number
  }
  schedule: LessonItem[]
  assignments: AssignmentItem[]
  progress: { subject: string; percent: number }[]
  announcements: AnnouncementItem[]
}

export interface TeacherSummary {
  role: 'teacher'
  stats: {
    classes_today: number
    students: number
    to_grade: number
    attendance_rate: number | null
  }
  today_classes: LessonItem[]
  to_grade: { title: string; class_name: string; count: number; due_at: string }[]
  attention: { name: string; kind: AttentionKind; value: number | null; count: number }[]
}

export type DashboardSummary = ParentSummary | StudentSummary | TeacherSummary
