export type Message = {
  role: "user" | "assistant";
  content: string;
};

export type User = {
  id: number;
  email: string;
  created_at: string;
};

export type ChatSummary = {
  id: number;
  title: string;
  model: string;
  created_at: string;
  updated_at: string;
};

export type ChatDetail = ChatSummary & {
  messages: Array<Message & { id: number; created_at: string }>;
};
