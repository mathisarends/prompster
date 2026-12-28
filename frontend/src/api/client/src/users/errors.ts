import {
  forOperation,
  isAuthenticationRequiredProblem,
  isSessionInvalidProblem,
} from "../problems.ts";
import type {
  AuthenticationRequiredProblem,
  SessionInvalidProblem,
} from "../models.ts";

export type DeleteMeProblem = AuthenticationRequiredProblem | SessionInvalidProblem;
export const withDeleteMeErrors = forOperation<DeleteMeProblem>(isAuthenticationRequiredProblem, isSessionInvalidProblem);

export type GetDeleteInformationProblem = AuthenticationRequiredProblem | SessionInvalidProblem;
export const withGetDeleteInformationErrors = forOperation<GetDeleteInformationProblem>(isAuthenticationRequiredProblem, isSessionInvalidProblem);

export type GetMeProblem = AuthenticationRequiredProblem | SessionInvalidProblem;
export const withGetMeErrors = forOperation<GetMeProblem>(isAuthenticationRequiredProblem, isSessionInvalidProblem);
