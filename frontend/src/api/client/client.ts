import type { ClientConfig } from "./transport/http.js";
import type * as M from "./models.js";
import { codec } from "./codec.js";
import type { RequestOptions } from "./transport/http.js";
import { Http } from "./transport/http.js";
import { Sockets } from "./transport/sockets.js";
import { decodeError } from "./errors.js";

export function createClient(config: ClientConfig) {
  const http = new Http(config, decodeError);
  const sockets = new Sockets(config, decodeError);
  return {
    system: {
      healthCheck(options: RequestOptions = {}) {
        return http.request("GET", "/health", {}, options, (data) => codec.decode<M.HealthResponse>(data, "HealthResponse"));
      },
      readinessCheck(options: RequestOptions = {}) {
        return http.request("GET", "/readiness", {}, options, (data) => codec.decode<M.ReadinessResponse>(data, "ReadinessResponse"));
      },
    },
    auth: {
      googleLogin(options: RequestOptions = {}) {
        return http.request("GET", "/api/v1/auth/google/login", {}, options, (data) => codec.decode<Blob>(data, null), true);
      },
      streamGoogleLogin(options: RequestOptions = {}) {
        return http.stream("GET", "/api/v1/auth/google/login", {}, options);
      },
      googleCallback(input: { state: string; code?: string | null | undefined; error?: string | null | undefined }, options: RequestOptions = {}) {
        return http.request("GET", "/api/v1/auth/google/callback", {query: {"state": input.state, "code": input.code, "error": input.error}}, options, (data) => codec.decode<Blob>(data, null), true);
      },
      streamGoogleCallback(input: { state: string; code?: string | null | undefined; error?: string | null | undefined }, options: RequestOptions = {}) {
        return http.stream("GET", "/api/v1/auth/google/callback", {query: {"state": input.state, "code": input.code, "error": input.error}}, options);
      },
      spotifyLogin(options: RequestOptions = {}) {
        return http.request("GET", "/api/v1/auth/spotify/login", {}, options, (data) => codec.decode<Blob>(data, null), true);
      },
      streamSpotifyLogin(options: RequestOptions = {}) {
        return http.stream("GET", "/api/v1/auth/spotify/login", {}, options);
      },
      spotifyLoginCallback(input: { state: string; code?: string | null | undefined; error?: string | null | undefined }, options: RequestOptions = {}) {
        return http.request("GET", "/api/v1/auth/spotify/callback", {query: {"state": input.state, "code": input.code, "error": input.error}}, options, (data) => codec.decode<Blob>(data, null), true);
      },
      streamSpotifyLoginCallback(input: { state: string; code?: string | null | undefined; error?: string | null | undefined }, options: RequestOptions = {}) {
        return http.stream("GET", "/api/v1/auth/spotify/callback", {query: {"state": input.state, "code": input.code, "error": input.error}}, options);
      },
      logout(options: RequestOptions = {}) {
        return http.request("POST", "/api/v1/auth/logout", {}, options, (data) => codec.decode<void>(data, null));
      },
      refresh(options: RequestOptions = {}) {
        return http.request("POST", "/api/v1/auth/refresh", {}, options, (data) => codec.decode<void>(data, null));
      },
    },
    users: {
      getMe(options: RequestOptions = {}) {
        return http.request("GET", "/api/v1/users/me", {}, options, (data) => codec.decode<M.UserMeResponse>(data, "UserMeResponse"));
      },
      getDeleteInformation(options: RequestOptions = {}) {
        return http.request("GET", "/api/v1/users/me/delete-information", {}, options, (data) => codec.decode<M.UserDeleteInformationResponse>(data, "UserDeleteInformationResponse"));
      },
      deleteMe(options: RequestOptions = {}) {
        return http.request("DELETE", "/api/v1/users/me", {}, options, (data) => codec.decode<void>(data, null));
      },
    },
    spotify: {
      connect(options: RequestOptions = {}) {
        return http.request("GET", "/api/v1/auth/spotify/connect", {}, options, (data) => codec.decode<Blob>(data, null), true);
      },
      streamConnect(options: RequestOptions = {}) {
        return http.stream("GET", "/api/v1/auth/spotify/connect", {}, options);
      },
      disconnect(options: RequestOptions = {}) {
        return http.request("DELETE", "/api/v1/auth/spotify", {}, options, (data) => codec.decode<void>(data, null));
      },
      getAccessToken(options: RequestOptions = {}) {
        return http.request("GET", "/api/v1/auth/spotify/token", {}, options, (data) => codec.decode<M.SpotifyAccessTokenResponse>(data, "SpotifyAccessTokenResponse"));
      },
      search(input: { query: string; types?: Array<M.SpotifySearchType> | undefined; limit?: number | undefined }, options: RequestOptions = {}) {
        return http.request("GET", "/api/v1/spotify/search", {query: {"query": input.query, "types": codec.encode(input.types, {"items": "SpotifySearchType"}), "limit": input.limit}}, options, (data) => codec.decode<M.SpotifyUnifiedSearchResponse>(data, "SpotifyUnifiedSearchResponse"));
      },
    },
    llm: {
      listOptions(options: RequestOptions = {}) {
        return http.request("GET", "/api/v1/llm-options", {}, options, (data) => codec.decode<M.LLMOptionsResponse>(data, "LLMOptionsResponse"));
      },
    },
    session: {
      async connect(options: RequestOptions = {}) {
        const session = await sockets.connect("/api/v1/sessions/rpc", {path: {}}, options);
        return {
          close: () => session.close(),
          [Symbol.asyncDispose]: () => session.close(),
          sendMessage(input: { sessionId: string; content: string; modelId?: string | null | undefined; attachments?: Array<M.SessionMessageAttachmentRequest> | undefined; imageAttachments?: Array<M.ImageAttachmentReferenceRequest> | undefined }, options: RequestOptions = {}) {
            return session.stream("session.send_message", {"message": {"sessionId": input.sessionId, "content": input.content, "modelId": input.modelId, "attachments": codec.encode(input.attachments, {"items": "SessionMessageAttachmentRequest"}), "imageAttachments": codec.encode(input.imageAttachments, {"items": "ImageAttachmentReferenceRequest"})}}, options, (data) => codec.decode<M.SessionStreamEvent>(data, "SessionStreamEvent"));
          },
          completeOnboarding(input: { sessionId: string; modelId?: string | null | undefined }, options: RequestOptions = {}) {
            return session.stream("session.complete_onboarding", {"session_id": input.sessionId, "model_id": input.modelId}, options, (data) => codec.decode<M.SessionStreamEvent>(data, "SessionStreamEvent"));
          },
          watchRun(input: { sessionId: string; runId: string }, options: RequestOptions = {}) {
            return session.stream("session.watch_run", {"session_id": input.sessionId, "run_id": input.runId}, options, (data) => codec.decode<M.SessionStreamEvent>(data, "SessionStreamEvent"));
          },
          exportSpotify(input: { sessionId: string }, options: RequestOptions = {}) {
            return session.stream("session.export_spotify", {"session_id": input.sessionId}, options, (data) => codec.decode<M.SpotifyExportEvent>(data, "SpotifyExportEvent"));
          },
          stopRun(input: { sessionId: string }, options: RequestOptions = {}) {
            return session.request("session.stop_run", {"session_id": input.sessionId}, options, (data) => codec.decode<void>(data, null));
          },
          pauseRun(input: { sessionId: string }, options: RequestOptions = {}) {
            return session.request("session.pause_run", {"session_id": input.sessionId}, options, (data) => codec.decode<void>(data, null));
          },
          resumeRun(input: { sessionId: string }, options: RequestOptions = {}) {
            return session.request("session.resume_run", {"session_id": input.sessionId}, options, (data) => codec.decode<void>(data, null));
          },
        };
      },
      list(input: { q?: string | null | undefined; limit?: number | undefined; offset?: number | undefined } = {}, options: RequestOptions = {}) {
        return http.request("GET", "/api/v1/sessions", {query: {"q": input.q, "limit": input.limit, "offset": input.offset}}, options, (data) => codec.decode<M.SessionSummaryListResponse>(data, "SessionSummaryListResponse"));
      },
      create(options: RequestOptions = {}) {
        return http.request("POST", "/api/v1/sessions", {}, options, (data) => codec.decode<M.SessionResponse>(data, "SessionResponse"));
      },
      getEntryKindSchema(options: RequestOptions = {}) {
        return http.request("GET", "/api/v1/sessions/entries/kind/schema", {}, options, (data) => codec.decode<M.EntryKindSchema>(data, "EntryKindSchema"));
      },
      get(input: { sessionId: string }, options: RequestOptions = {}) {
        return http.request("GET", "/api/v1/sessions/{session_id}", {path: {"session_id": input.sessionId}}, options, (data) => codec.decode<M.SessionResponse>(data, "SessionResponse"));
      },
      getActiveRun(input: { sessionId: string }, options: RequestOptions = {}) {
        return http.request("GET", "/api/v1/sessions/{session_id}/run", {path: {"session_id": input.sessionId}}, options, (data) => codec.decode<M.ActiveRunResponse>(data, "ActiveRunResponse"));
      },
      submitOnboardingAnswer(input: { sessionId: string; questionId: string; answer?: string | null | undefined; answers?: Array<string> | undefined }, options: RequestOptions = {}) {
        return http.request("POST", "/api/v1/sessions/{session_id}/onboarding-answer", {path: {"session_id": input.sessionId}, body: {"questionId": input.questionId, "answer": input.answer, "answers": codec.encode(input.answers, {"items": null})}}, options, (data) => codec.decode<M.SessionResponse>(data, "SessionResponse"));
      },
      update(input: { sessionId: string; title: string }, options: RequestOptions = {}) {
        return http.request("PATCH", "/api/v1/sessions/{session_id}", {path: {"session_id": input.sessionId}, body: {"title": input.title}}, options, (data) => codec.decode<M.SessionResponse>(data, "SessionResponse"));
      },
      star(input: { sessionId: string }, options: RequestOptions = {}) {
        return http.request("POST", "/api/v1/sessions/{session_id}/star", {path: {"session_id": input.sessionId}}, options, (data) => codec.decode<M.SessionResponse>(data, "SessionResponse"));
      },
      unstar(input: { sessionId: string }, options: RequestOptions = {}) {
        return http.request("POST", "/api/v1/sessions/{session_id}/unstar", {path: {"session_id": input.sessionId}}, options, (data) => codec.decode<M.SessionResponse>(data, "SessionResponse"));
      },
      delete(input: { sessionId: string }, options: RequestOptions = {}) {
        return http.request("DELETE", "/api/v1/sessions/{session_id}", {path: {"session_id": input.sessionId}}, options, (data) => codec.decode<void>(data, null));
      },
      restoreCurationEvent(input: { sessionId: string; eventId: string }, options: RequestOptions = {}) {
        return http.request("POST", "/api/v1/sessions/{session_id}/curation-events/{event_id}/restore", {path: {"session_id": input.sessionId, "event_id": input.eventId}}, options, (data) => codec.decode<M.SessionResponse>(data, "SessionResponse"));
      },
      addTrack(input: { sessionId: string; title: string; artist: string; year: number; spotifyUri?: string | null | undefined; coverUrl?: string | null | undefined }, options: RequestOptions = {}) {
        return http.request("POST", "/api/v1/sessions/{session_id}/tracks", {path: {"session_id": input.sessionId}, body: {"title": input.title, "artist": input.artist, "year": input.year, "spotifyUri": input.spotifyUri, "coverUrl": input.coverUrl}}, options, (data) => codec.decode<M.PlaylistTrackResponse>(data, "PlaylistTrackResponse"));
      },
      addSpotifyTrack(input: { sessionId: string; spotifyUri: string }, options: RequestOptions = {}) {
        return http.request("POST", "/api/v1/sessions/{session_id}/tracks/spotify", {path: {"session_id": input.sessionId}, body: {"spotifyUri": input.spotifyUri}}, options, (data) => codec.decode<M.PlaylistTrackResponse>(data, "PlaylistTrackResponse"));
      },
      removeTrack(input: { sessionId: string; trackId: string }, options: RequestOptions = {}) {
        return http.request("DELETE", "/api/v1/sessions/{session_id}/tracks/{track_id}", {path: {"session_id": input.sessionId, "track_id": input.trackId}}, options, (data) => codec.decode<void>(data, null));
      },
      exportPdf(input: { sessionId: string; pages?: number | null | undefined }, options: RequestOptions = {}) {
        return http.request("GET", "/api/v1/sessions/{session_id}/playlist/pdf", {path: {"session_id": input.sessionId}, query: {"pages": input.pages}}, options, (data) => codec.decode<Blob>(data, null), true);
      },
      streamExportPdf(input: { sessionId: string; pages?: number | null | undefined }, options: RequestOptions = {}) {
        return http.stream("GET", "/api/v1/sessions/{session_id}/playlist/pdf", {path: {"session_id": input.sessionId}, query: {"pages": input.pages}}, options);
      },
    },
    imageAttachments: {
      upload(input: { file: Blob }, options: RequestOptions = {}) {
        return http.request("POST", "/api/v1/image-attachments", {files: {"file": input.file}}, options, (data) => codec.decode<M.UploadedImageAttachmentResponse>(data, "UploadedImageAttachmentResponse"));
      },
    },
  };
}

export type PrompsterClient = ReturnType<typeof createClient>;
export type SessionSession = Awaited<ReturnType<PrompsterClient["session"]["connect"]>>;
