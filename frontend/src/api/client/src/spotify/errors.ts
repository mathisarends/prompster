import {
  forOperation,
  isAuthenticationRequiredProblem,
  isSpotifyConnectionNotFoundProblem,
  isSpotifyTokenRevokedProblem,
} from "../problems.ts";
import type { AuthenticationRequiredProblem } from "../models.ts";
import type {
  SpotifyConnectionNotFoundProblem,
  SpotifyTokenRevokedProblem,
} from "./models.ts";

export type ConnectProblem = AuthenticationRequiredProblem;
export const withConnectErrors = forOperation<ConnectProblem>(isAuthenticationRequiredProblem);

export type DisconnectProblem = AuthenticationRequiredProblem;
export const withDisconnectErrors = forOperation<DisconnectProblem>(isAuthenticationRequiredProblem);

export type GetAccessTokenProblem = AuthenticationRequiredProblem | SpotifyConnectionNotFoundProblem | SpotifyTokenRevokedProblem;
export const withGetAccessTokenErrors = forOperation<GetAccessTokenProblem>(isAuthenticationRequiredProblem, isSpotifyConnectionNotFoundProblem, isSpotifyTokenRevokedProblem);

export type SearchProblem = AuthenticationRequiredProblem;
export const withSearchErrors = forOperation<SearchProblem>(isAuthenticationRequiredProblem);
