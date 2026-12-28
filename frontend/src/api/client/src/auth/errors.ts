import {
  forOperation,
  isAuthenticationRequiredProblem,
  isSessionInvalidProblem,
} from "../problems.ts";
import type {
  AuthenticationRequiredProblem,
  SessionInvalidProblem,
} from "../models.ts";

export type RefreshProblem = AuthenticationRequiredProblem | SessionInvalidProblem;
export const withRefreshErrors = forOperation<RefreshProblem>(isAuthenticationRequiredProblem, isSessionInvalidProblem);
