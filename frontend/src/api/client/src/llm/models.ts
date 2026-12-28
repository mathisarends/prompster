export type LlmCapabilitiesResponse = {
  reasoningEffort: ReasoningEffort[];
  temperature: boolean;
};

export type LlmDefaultsResponse = {
  reasoningEffort: ReasoningEffort | null;
};

export type LlmOptionResponse = {
  capabilities: LlmCapabilitiesResponse;
  defaults: LlmDefaultsResponse;
  id: string;
  isDefault: boolean;
  label: string;
  profile: string;
  provider: LlmProvider;
};

export type LlmOptionsResponse = {
  items: LlmOptionResponse[];
};

export type LlmProvider = "openai" | "codex";

export type ReasoningEffort = "low" | "medium" | "high" | "xhigh";
