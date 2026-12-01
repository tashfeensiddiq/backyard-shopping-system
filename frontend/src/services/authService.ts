const API_URL = "http://127.0.0.1:8000";

export interface User {
  id: number;
  name: string;
  email: string;
  is_verified: boolean;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface RegisterData {
  name: string;
  email: string;
  password: string;
}

export interface LoginData {
  email: string;
  password: string;
}


// Register user
export async function register(data: RegisterData) {
  const response = await fetch(`${API_URL}/auth/register`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(data),
  });

  const result = await response.json();

  if (!response.ok) {
    throw new Error(result.detail || "Registration failed.");
  }

  return result;
}


// Verify email
export async function verifyEmail(email: string, code: string) {
  const response = await fetch(`${API_URL}/auth/verify-email`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      email,
      code,
    }),
  });

  const result = await response.json();

  if (!response.ok) {
    throw new Error(result.detail || "Email verification failed.");
  }

  return result;
}


// Login
export async function login(data: LoginData): Promise<LoginResponse> {
  const response = await fetch(`${API_URL}/auth/login`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(data),
  });

  const result = await response.json();

  if (!response.ok) {
    throw new Error(result.detail || "Login failed.");
  }

  // Save token and user information
  localStorage.setItem("access_token", result.access_token);
  localStorage.setItem("user", JSON.stringify(result.user));

  return result;
}


// Get saved token
export function getToken(): string | null {
  return localStorage.getItem("access_token");
}


// Get saved user
export function getUser(): User | null {
  const user = localStorage.getItem("user");

  if (!user) {
    return null;
  }

  try {
    return JSON.parse(user);
  } catch {
    return null;
  }
}


// Check authentication status
export function isAuthenticated(): boolean {
  return !!getToken();
}


// Logout
export function logout(): void {
  localStorage.removeItem("access_token");
  localStorage.removeItem("user");
}

// Request password reset code
export async function forgotPassword(email: string) {
  const response = await fetch(`${API_URL}/auth/forgot-password`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ email }),
  });

  const result = await response.json();

  if (!response.ok) {
    throw new Error(result.detail || "Unable to request password reset.");
  }

  return result;
}


// Reset password using email code
export async function resetPassword(
  email: string,
  code: string,
  newPassword: string
) {
  const response = await fetch(`${API_URL}/auth/reset-password`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      email,
      code,
      new_password: newPassword,
    }),
  });

  const result = await response.json();

  if (!response.ok) {
    throw new Error(result.detail || "Password reset failed.");
  }

  return result;
}


// Change password for logged-in user
export async function changePassword(
  currentPassword: string,
  newPassword: string
) {
  const token = getToken();

  if (!token) {
    throw new Error("Please log in before changing your password.");
  }

  const response = await fetch(`${API_URL}/auth/change-password`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${token}`,
    },
    body: JSON.stringify({
      current_password: currentPassword,
      new_password: newPassword,
    }),
  });

  const result = await response.json();

  if (!response.ok) {
    throw new Error(result.detail || "Password change failed.");
  }

  return result;
}
