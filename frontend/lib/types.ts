export type JobStatus =
  | "uploaded"
  | "analyzed"
  | "pending_payment"
  | "paid"
  | "processing"
  | "done"
  | "failed"
  | "expired";

export interface Job {
  id: string;
  status: JobStatus;
  job_type?: "pdf" | "text" | "image";
  original_filename: string;
  char_count: number;
  page_count: number;
  is_scanned: boolean;
  source_lang: string;
  target_lang: string;
  output_format: string;
  preview_text: string;
  price_cents: number;
  price_euros: number;
  created_at: string;
  expires_at: string;
  download_url: string | null;
  skip_block_indices: number[];
  translated_text?: string;
}

export interface DebugLine {
  text: string;
  size: number;
  bold: boolean;
  italic: boolean;
  line_type?: "prose" | "formula" | "code";
}

export interface DebugBlock {
  index: number;
  page: number;
  type: "text" | "image";
  will_translate: boolean;
  skip_reason: string | null;
  full_text: string | null;
  lines: DebugLine[];
}

export interface DebugData {
  filename: string;
  variant: string;
  total_blocks: number;
  translatable: number;
  skipped: number;
  blocks: DebugBlock[];
}

export const LANGUAGES: Record<string, string> = {
  AUTO: "Визначити автоматично",
  RU: "Російська",
  UA: "Українська",
  EN: "Англійська",
  IT: "Італійська",
  DE: "Німецька",
  FR: "Французька",
  TR: "Турецька",
  ES: "Іспанська",
};

export const TARGET_LANGUAGES = Object.entries(LANGUAGES).filter(
  ([code]) => code !== "AUTO"
);
