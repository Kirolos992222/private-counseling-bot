import React, { useState, useEffect } from 'react';
import { useUser, SignInButton, SignUpButton } from '@clerk/clerk-react';
import ChatInterface from './components/chat/ChatInterface';
import Header from './components/layout/Header';
import { conversationService, authService } from './services/api';
import { User, Conversation, Message } from './types';

function App() {
  const { user: clerkUser, isLoaded, isSignedIn } = useUser();
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [currentConversation, setCurrentConversation] = useState<Conversation | null>(null);
  const [messages, setMessages] = useState<Message[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [pendingConversationId, setPendingConversationId] = useState<string | null>(null);
  const [userInitialized, setUserInitialized] = useState(false);
  const [isRegistering, setIsRegistering] = useState(false);
  const [initializationError, setInitializationError] = useState<string | null>(null);

  // Handle pending conversation selection after conversations load
  useEffect(() => {
    if (pendingConversationId && conversations.length > 0) {
      const newConversation = conversations.find(c => c._id === pendingConversationId);
      if (newConversation) {
        setCurrentConversation(newConversation);
        setMessages([]);
        setPendingConversationId(null);
      }
    }
  }, [conversations, pendingConversationId]);

  // Auto-load conversations and create chat when user signs in
  useEffect(() => {
    if (isLoaded && isSignedIn && clerkUser?.emailAddresses[0]?.emailAddress && !userInitialized) {
      const userEmail = clerkUser.emailAddresses[0].emailAddress;
      // Generate unique username from email if no name provided
      const username = clerkUser.username || 
                      clerkUser.firstName || 
                      clerkUser.emailAddresses[0].emailAddress.split('@')[0] || 
                      `user_${Date.now()}`;
      console.log('🔐 Clerk user signed in:', { email: userEmail, username });
      initializeUser(userEmail, username);
    } else if (isLoaded && !isSignedIn) {
      // Reset state when user signs out
      console.log('🔓 User signed out, resetting state');
      setUserInitialized(false);
      setIsRegistering(false);
      setInitializationError(null);
      setConversations([]);
      setCurrentConversation(null);
      setMessages([]);
    }
  }, [isLoaded, isSignedIn, clerkUser, userInitialized]);

  const initializeUser = async (email: string, username: string) => {
    try {
      setInitializationError(null);
      console.log('🔍 Checking if user exists in MongoDB:', email);
      
      // First try to load conversations (this checks if user exists in our MongoDB)
      await loadConversations(email);
      console.log('✅ User found in MongoDB, initialization complete');
      setUserInitialized(true);
    } catch (error: any) {
      // If we get 401, user exists in Clerk but not in our MongoDB - register them
      if (error.response?.status === 401) {
        try {
          setIsRegistering(true);
          console.log('📝 User not found in MongoDB, registering new user...');
          console.log('Registration details:', { email, username });
          
          const registerResponse = await authService.register(email, username);
          console.log('✅ User registered successfully in MongoDB:', registerResponse.data);
          
          // Now try loading conversations again
          await loadConversations(email);
          setUserInitialized(true);
          console.log('🎉 User initialization complete');
          
        } catch (registerError: any) {
          console.error('❌ Error registering user:', registerError);
          
          // Check if it's a username conflict
          if (registerError.response?.status === 400) {
            console.log('🔄 Username conflict detected, trying with unique username...');
            
            // Try with a unique username based on email + timestamp
            const uniqueUsername = `${email.split('@')[0]}_${Date.now()}`;
            try {
              const retryResponse = await authService.register(email, uniqueUsername);
              console.log('✅ User registered with unique username:', retryResponse.data);
              
              await loadConversations(email);
              setUserInitialized(true);
              console.log('🎉 User initialization complete after retry');
            } catch (retryError) {
              console.error('❌ Error on retry:', retryError);
              setInitializationError('Failed to register user. Please try refreshing the page.');
              setUserInitialized(true); // Prevent infinite loop
            }
          } else {
            setInitializationError('Failed to register user. Please try refreshing the page.');
            setUserInitialized(true); // Prevent infinite loop
          }
        } finally {
          setIsRegistering(false);
        }
      } else {
        console.error('❌ Error initializing user:', error);
        setInitializationError('Failed to load user data. Please try refreshing the page.');
        setUserInitialized(true); // Prevent infinite loop
      }
    }
  };

  const loadConversations = async (email: string) => {
    try {
      setIsLoading(true);
      const response = await conversationService.getUserConversations(email);
      console.log('Load conversations response:', response.data);
      
      // Backend returns: { success: true, data: { conversations: [...] } }
      const responseData = response.data as any;
      if (responseData?.data?.conversations && Array.isArray(responseData.data.conversations)) {
        setConversations(responseData.data.conversations as Conversation[]);
      } else if (responseData?.data?.conversations?.length === 0) {
        // No conversations exist, auto-create first one
        await handleCreateNewChat();
      }
    } catch (error: any) {
      console.error('Error loading conversations:', error);
      // Re-throw error so initializeUser can handle 401s and other errors
      throw error;
    } finally {
      setIsLoading(false);
    }
  };

  const handleCreateNewChat = async (): Promise<void> => {
    if (!clerkUser?.emailAddresses[0]?.emailAddress) return;

    try {
      setIsLoading(true);
      const userEmail = clerkUser.emailAddresses[0].emailAddress;
      
      console.log('Creating new chat for user:', userEmail);
      const response = await conversationService.createConversation(userEmail, 'New Chat');
      console.log('Create conversation response:', response.data);

      // Backend returns: { success: true, data: { conversation_id: "..." } }
      const responseData = response.data as any;
      if (responseData?.success && responseData?.data?.conversation_id) {
        console.log('✅ New chat created successfully, reloading conversations...');
        // Reload conversations to get the full conversation object
        await loadConversations(userEmail);
      } else {
        console.error('❌ Unexpected response format:', responseData);
      }
    } catch (error) {
      console.error('❌ Error creating new chat:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleSelectConversation = async (conversationId: string) => {
    if (!clerkUser?.emailAddresses[0]?.emailAddress) return;

    try {
      setIsLoading(true);
      const userEmail = clerkUser.emailAddresses[0].emailAddress;
      
      const conversation = conversations.find(c => c._id === conversationId);
      if (conversation) {
        setCurrentConversation(conversation);
        const response = await conversationService.getMessages(conversationId, userEmail);
        console.log('Messages response:', response.data);
        
        // Handle backend response format
        const responseData = response.data as any;
        if (responseData?.data?.messages) {
          setMessages(responseData.data.messages as Message[]);
        } else {
          setMessages([]);
        }
      }
    } catch (error) {
      console.error('Error loading conversation:', error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleDeleteConversation = async (conversationId: string) => {
    if (!clerkUser?.emailAddresses[0]?.emailAddress) return;
    if (!conversationId || conversationId === 'undefined') {
      console.error('❌ Cannot delete conversation: invalid ID:', conversationId);
      return;
    }

    try {
      console.log('🗑️ Deleting conversation:', conversationId);
      const userEmail = clerkUser.emailAddresses[0].emailAddress;
      await conversationService.deleteConversation(conversationId, userEmail);
      
      setConversations(prev => prev.filter(c => c._id !== conversationId));
      
      if (currentConversation?._id === conversationId) {
        setCurrentConversation(null);
        setMessages([]);
      }
      console.log('✅ Conversation deleted successfully');
    } catch (error) {
      console.error('❌ Error deleting conversation:', error);
    }
  };

  const handleSendMessage = async (content: string) => {
    if (!currentConversation || !clerkUser?.emailAddresses[0]?.emailAddress) return;

    try {
      setIsLoading(true);
      const userEmail = clerkUser.emailAddresses[0].emailAddress;
      
      console.log('Sending message to conversation:', currentConversation._id);
      
      // Add user message to UI immediately
      const userMessage: Message = {
        _id: `temp-${Date.now()}`,
        conversation_id: currentConversation._id,
        content,
        role: 'user',
        created_at: new Date().toISOString()
      };

      setMessages(prev => [...prev, userMessage]);

      // Send message to backend
      const response = await conversationService.sendMessage(currentConversation._id, content, userEmail);
      console.log('Send message response:', response);

      // For now, just reload messages to get the complete conversation
      // TODO: Handle streaming response properly
      await handleSelectConversation(currentConversation._id);
      
    } catch (error) {
      console.error('❌ Error sending message:', error);
      // Remove the temporary message on error
      setMessages(prev => prev.slice(0, -1));
    } finally {
      setIsLoading(false);
    }
  };

  const canCreateNewChat = !currentConversation || messages.length > 0;

  // Convert Clerk user to our User type
  const user: User | null = clerkUser ? {
    _id: clerkUser.id,
    username: clerkUser.username || clerkUser.firstName || 'User',
    email: clerkUser.emailAddresses[0]?.emailAddress || '',
    created_at: clerkUser.createdAt?.toISOString() || new Date().toISOString(),
    updated_at: clerkUser.updatedAt?.toISOString() || new Date().toISOString()
  } : null;

  // Show loading state while Clerk initializes
  if (!isLoaded) {
    return (
      <div className="loading-container">
        <div className="loading-content">
          <h2>Loading...</h2>
          <p>Initializing application...</p>
        </div>
      </div>
    );
  }

  // Show registration/welcome state
  if (isSignedIn && !userInitialized && isRegistering) {
    return (
      <div className="loading-container">
        <div className="loading-content">
          <h2>Welcome!</h2>
          <p>Setting up your account...</p>
          <div className="loading-spinner">⏳</div>
        </div>
      </div>
    );
  }

  // Show error state
  if (initializationError) {
    return (
      <div className="error-container">
        <div className="error-content">
          <h2>Something went wrong</h2>
          <p>{initializationError}</p>
          <button 
            onClick={() => window.location.reload()} 
            className="auth-button primary"
          >
            Refresh Page
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="App">
      {!isSignedIn ? (
        <div className="auth-container">
          <div className="auth-card">
            <h1>Welcome to Study Abroad Assistant</h1>
            <p>Please sign in to access your personalized chat experience.</p>
            <div className="auth-buttons">
              <SignInButton mode="modal">
                <button className="auth-button primary">Sign In</button>
              </SignInButton>
              <SignUpButton mode="modal">
                <button className="auth-button secondary">Sign Up</button>
              </SignUpButton>
            </div>
          </div>
        </div>
      ) : (
        user && (
          <>
            <Header />
            <ChatInterface
              user={user}
              conversations={conversations}
              currentConversation={currentConversation}
              messages={messages}
              isLoading={isLoading}
              onCreateNewChat={handleCreateNewChat}
              onSelectConversation={handleSelectConversation}
              onDeleteConversation={handleDeleteConversation}
              onSendMessage={handleSendMessage}
              canCreateNewChat={canCreateNewChat}
            />
          </>
        )
      )}
    </div>
  );
}

export default App;
