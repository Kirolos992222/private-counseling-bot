import React, { useState, useEffect } from 'react';

interface PrefilledCredentials {
  email: string;
  username: string;
}

interface LoginFormProps {
  onSwitchToRegister: () => void;
  onLogin: (email: string, username: string) => Promise<void>;
  prefilledCredentials?: PrefilledCredentials | null;
}

const LoginForm: React.FC<LoginFormProps> = ({ onSwitchToRegister, onLogin, prefilledCredentials }) => {
  const [formData, setFormData] = useState({
    username: '',
    email: ''
  });
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  // Auto-fill form when prefilled credentials are provided
  useEffect(() => {
    if (prefilledCredentials) {
      setFormData({
        username: prefilledCredentials.username,
        email: prefilledCredentials.email
      });
      setSuccess('Account created successfully! You can now login with your credentials.');
    }
  }, [prefilledCredentials]);

  const handleChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setFormData({
      ...formData,
      [e.target.name]: e.target.value
    });
    // Clear messages when user starts typing
    if (error) setError('');
    if (success) setSuccess('');
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setIsLoading(true);
    setError('');
    setSuccess('');

    try {
      await onLogin(formData.email, formData.username);
      setSuccess('Login successful! Setting up your session...');
    } catch (err: any) {
      setError(err.message || 'Login failed. Please try again.');
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="auth-container">
      <div className="logo">
        <h1>Study Abroad Bot</h1>
        <p>Your AI-powered counselling assistant</p>
      </div>

      <h2 className="auth-title">Welcome Back</h2>

      {error && <div className="error-message">{error}</div>}
      {success && <div className="success-message">{success}</div>}

      <form onSubmit={handleSubmit}>
        <div className="form-group">
          <label className="form-label" htmlFor="username">Username</label>
          <input
            type="text"
            id="username"
            name="username"
            className="form-input"
            required
            placeholder="Enter your username"
            value={formData.username}
            onChange={handleChange}
            disabled={isLoading}
          />
        </div>

        <div className="form-group">
          <label className="form-label" htmlFor="email">Email</label>
          <input
            type="email"
            id="email"
            name="email"
            className="form-input"
            required
            placeholder="Enter your email"
            value={formData.email}
            onChange={handleChange}
            disabled={isLoading}
          />
        </div>

        <button 
          type="submit" 
          className="auth-btn login" 
          disabled={isLoading}
        >
          {isLoading ? 'Logging in...' : 'Login'}
        </button>
      </form>

      <div className="auth-switch">
        Don't have an account?
        <button
          type="button"
          onClick={onSwitchToRegister}
          className="link-button"
        >
          Create one here
        </button>
      </div>
    </div>
  );
};

export default LoginForm;
