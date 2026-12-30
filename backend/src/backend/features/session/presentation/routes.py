from backend.presentation import api_v1

sessions_api = api_v1.prefix("/sessions")
session_api = sessions_api.prefix("/{session_id}")
