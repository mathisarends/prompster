import { forOperation, isServiceNotReadyProblem } from "../problems.ts";
import type { ServiceNotReadyProblem } from "./models.ts";

export type ReadinessCheckProblem = ServiceNotReadyProblem;
export const withReadinessCheckErrors = forOperation<ReadinessCheckProblem>(isServiceNotReadyProblem);
