export type UserDeleteInformationResponse = {
  sessionCount: number;
};

export type UserMeResponse = {
  createdAt: string;
  id: string;
  name: string;
  spotifyConnected: boolean;
  spotifyPremium: boolean;
};
