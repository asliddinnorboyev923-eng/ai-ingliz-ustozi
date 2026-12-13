export type Persona = "hazilkash" | "qattiqqol" | "mehribon" | "sarguzashtchi";
export type Group = "A" | "B" | "C";

export interface Limits {
  date: string;
  speaking: { used_seconds: number; limit_seconds: number; left_seconds: number };
  writing: { used: number; limit: number; left: number };
  questions: { used: number; limit: number; left: number };
}

export interface Me {
  id: number;
  role: "student" | "teacher" | "school_admin" | "admin";
  username: string;
  first_name: string;
  student?: {
    id: number;
    display_name: string;
    grade: number;
    group: Group;
    persona: Persona;
    classroom_id: number;
    has_ai_consent: boolean;
  };
  limits?: Limits;
}

export interface LessonListItem {
  slug: string;
  title: string;
  title_en: string;
  order: number;
  module: string;
  duration_seconds: number;
  progress: { watched_percent: number; completed: boolean } | null;
}

export interface Segment {
  order: number;
  kind: string;
  start_seconds: number;
  end_seconds: number;
  text_uz: string;
  text_en: string;
}

export interface Question {
  id: number;
  order: number;
  kind: "choice" | "fill" | "match";
  prompt: string;
  prompt_uz: string;
  image_url: string;
  choices: { id: number; text: string }[];
  data: { left?: string[]; right?: string[] };
}

export interface Quiz {
  slug: string;
  kind: string;
  title: string;
  questions: Question[];
}

export interface SpeakingTask {
  id: number;
  order: number;
  kind: string;
  prompt_uz: string;
  prompt_en: string;
  image_url: string;
  max_seconds: number;
  expected_texts: string[];
}

export interface WritingTask {
  id: number;
  order: number;
  prompt_uz: string;
  prompt_en: string;
  min_sentences: number;
  max_sentences: number;
}

/** Dialog kartochkasi: A savol beradi, B javob qaytaradi (juftlikda mashq). */
export interface DialogCard {
  a: string;
  b: string;
}

export interface LessonDetail {
  slug: string;
  title: string;
  title_en: string;
  video_url: string;
  duration_seconds: number;
  vocabulary: { en: string; uz: string }[];
  topics: { slug: string; name: string; name_uz: string }[];
  segments: Segment[];
  quizzes: Quiz[];
  speaking_tasks: SpeakingTask[];
  writing_tasks: WritingTask[];
  dialog_cards: DialogCard[];
}

export interface QuizResult {
  id: number;
  score: number;
  max_score: number;
  score_10: number;
  answers: {
    question: number;
    answer: unknown;
    correct: boolean;
    topic: string;
    correct_answer: unknown;
    explanation_uz: string;
  }[];
}

export interface AIError {
  original: string;
  correction: string;
  type: string;
  topic: string;
  explanation_uz: string;
  start?: number;
  end?: number;
}

export type AttemptStatus = "pending" | "processing" | "done" | "failed";

export interface SpeakingAttempt {
  id: number;
  task: number;
  status: AttemptStatus;
  transcript: string;
  scores: Record<string, number>;
  overall: number | null;
  errors: AIError[];
  persona: Persona;
  feedback_text: string;
  feedback_audio_url: string | null;
  duration_seconds: number;
  teacher_score: number | null;
  teacher_comment: string;
  created_at: string;
  error_message: string;
}

export interface WritingSubmission {
  id: number;
  task: number;
  text: string;
  status: AttemptStatus;
  errors: AIError[];
  scores: Record<string, number>;
  overall: number | null;
  persona: Persona;
  feedback_text: string;
  corrected_text: string;
  teacher_score: number | null;
  teacher_comment: string;
  created_at: string;
  error_message: string;
}

export interface Classroom {
  id: number;
  grade: number;
  letter: string;
  group: Group;
  join_code: string;
  school_name: string;
  student_count: number;
  uses_platform: boolean;
}

export interface StudentRow {
  id: number;
  display_name: string;
  persona: Persona;
  lessons_completed: number;
  speaking_avg: number | null;
  writing_avg: number | null;
  quiz_avg: number | null;
  last_activity: string | null;
  inactive: boolean;
  has_ai_consent: boolean;
}

export interface WeakTopic {
  topic: string;
  name_uz: string;
  errors: number;
  students: number;
}
