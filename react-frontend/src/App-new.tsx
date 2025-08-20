// import React, { useState, useEffect } from 'react';
// import { useUser, SignInButton, SignUpButton } from '@clerk/clerk-react';
// import ChatInterface from './components/chat/ChatInterface';
// import { conversationService } from './services/api';
// import { User, Conversation, Message } from './types';

// function App() {
//   const { user: clerkUser, isLoaded, isSignedIn } = useUser();
//   const [conversations, setConversations] = useState<Conversation[]>([]);
//   const [currentConversation, setCurrentConversation] = useState<Conversation | null>(null);
//   const [messages, setMessages] = useState<Message[]>([]);
//   const [isLoading, setIsLoading] = useState(false);
//   const [pendingConversationId, setPendingConversationId] = useState<string | null>(null);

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

//   // Auto-load conversations and create chat when user signs in
//   useEffect(() => {
//     if (isLoaded && isSignedIn && clerkUser?.emailAddresses[0]?.emailAddress) {
//       const userEmail = clerkUser.emailAddresses[0].emailAddress;
//       loadConversations(userEmail);
//     }
//   }, [isLoaded, isSignedIn, clerkUser]);

//   const loadConversations = async (email: string) => {
//     try {
//       setIsLoading(true);
//       const response = await conversationService.getConversations(email);
      
//       if (response.conversations && response.conversations.length > 0) {
//         setConversations(response.conversations);
//       } else {
//         // Auto-create first conversation if none exist
//         await handleCreateNewChat();
//       }
//     } catch (error) {
//       console.error('Error loading conversations:', error);
//     } finally {
//       setIsLoading(false);
//     }
//   };

//   const handleCreateNewChat = async (): Promise<void> => {
//     if (!clerkUser?.emailAddresses[0]?.emailAddress) return;

//     try {
//       setIsLoading(true);
//       const userEmail = clerkUser.emailAddresses[0].emailAddress;
      
//       const response = await conversationService.createConversation({
//         user_email: userEmail,
//         title: 'New Chat'
//       });

//       if (response.conversation) {
//         const newConversation = response.conversation;
//         setConversations(prev => [newConversation, ...prev]);
//         setCurrentConversation(newConversation);
//         setMessages([]);
//       }
//     } catch (error) {
//       console.error('Error creating new chat:', error);
//     } finally {
//       setIsLoading(false);
//     }
//   };

//   const handleSelectConversation = async (conversationId: string) => {
//     if (!clerkUser?.emailAddresses[0]?.emailAddress) return;

//     try {
//       setIsLoading(true);
//       const userEmail = clerkUser.emailAddresses[0].emailAddress;
      
//       const conversation = conversations.find(c => c._id === conversationId);
//       if (conversation) {
//         setCurrentConversation(conversation);
//         const response = await conversationService.getMessages(conversationId, userEmail);
//         setMessages(response.messages || []);
//       }
//     } catch (error) {
//       console.error('Error loading conversation:', error);
//     } finally {
//       setIsLoading(false);
//     }
//   };

//   const handleDeleteConversation = async (conversationId: string) => {
//     if (!clerkUser?.emailAddresses[0]?.emailAddress) return;

//     try {
//       const userEmail = clerkUser.emailAddresses[0].emailAddress;
//       await conversationService.deleteConversation(conversationId, userEmail);
      
//       setConversations(prev => prev.filter(c => c._id !== conversationId));
      
//       if (currentConversation?._id === conversationId) {
//         setCurrentConversation(null);
//         setMessages([]);
//       }
//     } catch (error) {
//       console.error('Error deleting conversation:', error);
//     }
//   };

//   const handleSendMessage = async (content: string) => {
//     if (!currentConversation || !clerkUser?.emailAddresses[0]?.emailAddress) return;

//     try {
//       setIsLoading(true);
//       const userEmail = clerkUser.emailAddresses[0].emailAddress;
      
//       const userMessage: Message = {
//         _id: `temp-${Date.now()}`,
//         conversation_id: currentConversation._id,
//         content,
//         sender: 'user',
//         timestamp: new Date().toISOString()
//       };

//       setMessages(prev => [...prev, userMessage]);

//       const response = await conversationService.sendMessage({
//         conversation_id: currentConversation._id,
//         content,
//         user_email: userEmail
//       });

//       if (response.user_message && response.assistant_message) {
//         setMessages(prev => [
//           ...prev.slice(0, -1),
//           response.user_message,
//           response.assistant_message
//         ]);
//       }
//     } catch (error) {
//       console.error('Error sending message:', error);
//       setMessages(prev => prev.slice(0, -1));
//     } finally {
//       setIsLoading(false);
//     }
//   };

//   const canCreateNewChat = !currentConversation || messages.length > 0;

//   // Convert Clerk user to our User type
//   const user: User | null = clerkUser ? {
//     _id: clerkUser.id,
//     username: clerkUser.username || clerkUser.firstName || 'User',
//     email: clerkUser.emailAddresses[0]?.emailAddress || '',
//     created_at: clerkUser.createdAt?.toISOString() || new Date().toISOString(),
//     updated_at: clerkUser.updatedAt?.toISOString() || new Date().toISOString()
//   } : null;

//   // Show loading state while Clerk initializes
//   if (!isLoaded) {
//     return <div>Loading...</div>;
//   }

//   return (
//     <div className="App">
//       {!isSignedIn ? (
//         <div className="auth-container">
//           <div className="auth-card">
//             <h1>Welcome to Study Abroad Assistant</h1>
//             <p>Please sign in to access your personalized chat experience.</p>
//             <div className="auth-buttons">
//               <SignInButton mode="modal">
//                 <button className="auth-button primary">Sign In</button>
//               </SignInButton>
//               <SignUpButton mode="modal">
//                 <button className="auth-button secondary">Sign Up</button>
//               </SignUpButton>
//             </div>
//           </div>
//         </div>
//       ) : (
//         user && (
//           <ChatInterface
//             user={user}
//             conversations={conversations}
//             currentConversation={currentConversation}
//             messages={messages}
//             isLoading={isLoading}
//             onCreateNewChat={handleCreateNewChat}
//             onSelectConversation={handleSelectConversation}
//             onDeleteConversation={handleDeleteConversation}
//             onSendMessage={handleSendMessage}
//             canCreateNewChat={canCreateNewChat}
//           />
//         )
//       )}
//     </div>
//   );
// }

// export default App;

export {};
