export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
  expires_at: string;
}

export interface AuthUser {
  id: string;
  username: string;
  display_name: string;
  email: string | null;
  phone: string | null;
  status: string;
  last_login_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface LoginResult {
  tokens: AuthTokens;
  user: AuthUser;
}

export interface MeResult {
  user: AuthUser;
  roles: string[];
  permissions: string[];
}

export interface RefreshPayload {
  refresh_token: string;
}
