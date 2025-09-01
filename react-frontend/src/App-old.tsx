// import React, { useState, useEffect } from 'react';
// import LoginForm from './components/auth/LoginForm';
// import RegisterForm from './components/auth/RegisterForm';
// import ChatInterface from './components/chat/ChatInterface';
// import { authService, conversationService } from './services/api';
// import { User, Conversation, Message } from './types';

// type ViewMode = 'login' | 'register' | 'chat';

// interface PrefilledCredentials {
//   email: string;
//   username: string;
// }

// function App() {
//   const [viewMode, setViewMode] = useState<ViewMode>('login');
//   const [user, setUser] = useState<User | null>(null);
//   const [conversations, setConversations] = useState<Conversation[]>([]);
//   const [currentConversation, setCurrentConversation] = useState<Conversation | null>(null);
//   const [messages, setMessages] = useState<Message[]>([]);
//   const [isLoading, setIsLoading] = useState(false);
//   const [pendingConversationId, setPendingConversationId] = useState<string | null>(null);
//   const [prefilledCredentials, setPrefilledCredentials] = useState<PrefilledCredentials | null>(null);

//   // Check if user is already logged in on mount
//   useEffect(() => {
//     const savedUser = localStorage.getItem('currentUser');
//     if (savedUser) {
//       try {
//         const parsedUser = JSON.parse(savedUser);
//         setUser(parsedUser);
//         setViewMode('chat');
//         loadConversations(parsedUser.email);
//       } catch (error) {
//         localStorage.removeItem('currentUser');
//       }
//     }
//   }, []);

//   // Handle pending conversation selection after conversations load
//   useEffect(() => {
//     if (pendingConversationId && conversations.length > 0) {
//       const newConversation = conversations.find(c => c._id === pendingConversationId);
//       if (newConversation) {
//         setCurrentConversation(newConversation);
//         setMessages([]);
//         setPendingConversationId(null);
//       }
//     }
//   }, [conversations, pendingConversationId]);

//   const loadConversations = async (userEmail?: string) => {
//     const email = userEmail || user?.email;
//     if (!email) return;
    
//     try {
//       const response = await conversationService.getUserConversations(email);
//       if ((response.data as any).success) {
//         const conversations = (response.data as any).data?.conversations || [];
//         setConversations(conversations);
//       }
//     } catch (error) {
//       console.error('Failed to load conversations:', error);
//     }
//   };

//   const loadMessages = async (conversationId: string) => {
//     if (!user?.email) return;
    
//     try {
//       const response = await conversationService.getMessages(conversationId, user.email);
//       if ((response.data as any).success) {
//         const messages = (response.data as any).data || [];
//         setMessages(Array.isArray(messages) ? messages : []);
//       }
//     } catch (error) {
//       console.error('Failed to load messages:', error);
//       setMessages([]);
//     }
//   };

//   const handleLogin = async (email: string, username: string) => {
//     try {
//       const response = await authService.login(email, username);
      
//       if ((response.data as any).success) {
//         const userData = (response.data as any).data.user;
//         setUser(userData);
//         localStorage.setItem('currentUser', JSON.stringify(userData));
//         setViewMode('chat');
        
//         // Load conversations with the fresh userData.email to avoid race condition
//         await loadConversations(userData.email);
        
//         // Auto-create a new chat after login - simplified approach
//         setTimeout(async () => {
//           try {
//             const chatResponse = await conversationService.createConversation(userData.email, 'New Conversation');
//             if ((chatResponse.data as any).success) {
//               const conversationId = (chatResponse.data as any).data?.conversation_id;
//               if (conversationId) {
//                 // Reload conversations and set the new one as pending
//                 await loadConversations(userData.email);
//                 setPendingConversationId(conversationId);
//               }
//             }
//           } catch (error) {
//             console.error('Failed to auto-create chat:', error);
//           }
//         }, 500);
//       } else {
//         throw new Error((response.data as any).message || 'Login failed');
//       }
//     } catch (error: any) {
//       throw new Error(error.response?.data?.detail || error.message || 'Login failed');
//     }
//   };

//   const handleRegister = async (email: string, username: string) => {
//     try {
//       const response = await authService.register(email, username);
      
//       if (!(response.data as any).success) {
//         throw new Error((response.data as any).message || 'Registration failed');
//       }
      
//       // Save credentials and switch to login page
//       setPrefilledCredentials({ email, username });
//       setViewMode('login');
//     } catch (error: any) {
//       throw new Error(error.response?.data?.detail || error.message || 'Registration failed');
//     }
//   };

//   const handleCreateNewChat = async () => {
//     if (!user?.email) return;
    
//     try {
//       const response = await conversationService.createConversation(user.email, 'New Conversation');
      
//       if ((response.data as any).success) {
//         const conversationId = (response.data as any).data?.conversation_id;
//         if (conversationId) {
//           // Store the ID to select once conversations are reloaded
//           setPendingConversationId(conversationId);
//           // Reload conversations to get the updated list
//           await loadConversations();
//         }
//       }
//     } catch (error) {
//       console.error('Failed to create new conversation:', error);
//     }
//   };

//   const handleSelectConversation = async (conversationId: string) => {
//     const conversation = conversations.find(c => c._id === conversationId);
//     if (conversation) {
//       setCurrentConversation(conversation);
//       await loadMessages(conversationId);
//     }
//   };

//   const handleDeleteConversation = async (conversationId: string) => {
//     if (!user?.email) return;
    
//     try {
//       await conversationService.deleteConversation(conversationId, user.email);
//       setConversations(prev => prev.filter(c => c._id !== conversationId));
      
//       if (currentConversation?._id === conversationId) {
//         setCurrentConversation(null);
//         setMessages([]);
//       }
//     } catch (error) {
//       console.error('Failed to delete conversation:', error);
//     }
//   };

//   const handleSendMessage = async (content: string) => {
//     if (!currentConversation || !user?.email) return;

//     setIsLoading(true);
    
//     // Add user message immediately
//     const userMessage: Message = {
//       _id: Date.now().toString(),
//       conversation_id: currentConversation._id,
//       role: 'user',
//       content,
//       created_at: new Date().toISOString()
//     };
    
//     setMessages(prev => [...prev, userMessage]);

//     try {
//       const response = await conversationService.sendMessage(currentConversation._id, content, user.email);

//       if ((response.data as any).success) {
//         // Add assistant response
//         const assistantMessage: Message = {
//           _id: (response.data as any).data._id,
//           conversation_id: currentConversation._id,
//           role: 'assistant',
//           content: (response.data as any).data.content,
//           created_at: (response.data as any).data.created_at
//         };
        
//         setMessages(prev => [...prev, assistantMessage]);
//       }
//     } catch (error) {
//       console.error('Failed to send message:', error);
//       // Remove the user message if sending failed
//       setMessages(prev => prev.filter(m => m._id !== userMessage._id));
//     } finally {
//       setIsLoading(false);
//     }
//   };

//   const handleLogout = () => {
//     setUser(null);
//     setConversations([]);
//     setCurrentConversation(null);
//     setMessages([]);
//     setViewMode('login');
//     localStorage.removeItem('currentUser');
//   };

//   const canCreateNewChat = !currentConversation || messages.length > 0;

//   if (viewMode === 'login') {
//     return (
//       <LoginForm
//         onSwitchToRegister={() => {
//           setPrefilledCredentials(null); // Clear prefilled data when switching to register
//           setViewMode('register');
//         }}
//         onLogin={handleLogin}
//         prefilledCredentials={prefilledCredentials}
//       />
//     );
//   }

//   if (viewMode === 'register') {
//     return (
//       <RegisterForm
//         onSwitchToLogin={() => setViewMode('login')}
//         onRegister={handleRegister}
//       />
//     );
//   }

//   return (
//     <ChatInterface
//       user={user}
//       conversations={conversations}
//       currentConversation={currentConversation}
//       messages={messages}
//       isLoading={isLoading}
//       onCreateNewChat={handleCreateNewChat}
//       onSelectConversation={handleSelectConversation}
//       onDeleteConversation={handleDeleteConversation}
//       onSendMessage={handleSendMessage}
//       canCreateNewChat={canCreateNewChat}
//     />
//   );
// }

// export default App;

export {};
