import React, { useState, useRef, useEffect, useCallback } from 'react';
import {
  Container,
  Paper,
  TextInput,
  ActionIcon,
  Group,
  ScrollArea,
  Card,
  Badge,
  Text,
  Loader,
  Stack,
  Avatar,
  Button,
  Tooltip,
  useMantineColorScheme,
  useMantineTheme
} from '@mantine/core';
import { IconSend, IconMicrophone, IconRefresh, IconSquare } from '@tabler/icons-react';
import { motion, AnimatePresence } from 'framer-motion';
import { useAuth } from '../contexts/AuthContext';
import { chatAPI } from '../services/api';
import { ChatMessage as ChatMessageType } from '../types/index';

// CHAT MESSAGE COMPONENT 

const ChatMessage: React.FC<{ message: ChatMessageType }> = ({ message }) => {
  const isUser = message.isUser;
  const { colorScheme } = useMantineColorScheme();

  return (
    <motion.div
      initial={{ opacity: 0, y: 20 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.3 }}
    >
      <Group position={isUser ? 'right' : 'left'} mb="md">
        {!isUser && <Avatar color="blue" radius="xl">AI</Avatar>}
        <Stack spacing="xs" style={{ maxWidth: '70%' }}>
          <Paper
            p="md"
            radius="lg"
            style={{
              backgroundColor: isUser 
                ? (colorScheme === 'dark' ? '#228be6' : '#228be6')
                : (colorScheme === 'dark' ? '#373A40' : '#ffffff'),
              color: isUser ? '#ffffff' : 'inherit',
              border: colorScheme === 'light' && !isUser ? '1px solid #dee2e6' : 'none',
            }}
          >
            <Text size="sm">{message.text}</Text>
          </Paper>
        </Stack>
        {isUser && <Avatar color="gray" radius="xl">You</Avatar>}
      </Group>
    </motion.div>
  );
};

// ====================================================================
// CHAT COMPONENT
// ====================================================================

const Chat: React.FC = () => {
  const { user } = useAuth();
  const [messages, setMessages] = useState<ChatMessageType[]>([]);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [sessionId, setSessionId] = useState<string>('');
  const [currentSessionStart, setCurrentSessionStart] = useState<Date | null>(null);
  const [isRecording, setIsRecording] = useState(false);
  const viewport = useRef<HTMLDivElement>(null);
  const theme = useMantineTheme();
  
  // Voice/Speech Refs
  const recognitionRef = useRef<any>(null);


  // --- CORE LOGIC FUNCTIONS ---

  // 1. Text-to-Speech (TTS)
  const speakResponse = useCallback((text: string) => {
    if ('speechSynthesis' in window) {
      if (window.speechSynthesis.speaking) {
        window.speechSynthesis.cancel();
      }
      const utterance = new SpeechSynthesisUtterance(text);
      window.speechSynthesis.speak(utterance);
    } else {
      console.warn('Text-to-Speech not supported in this browser.');
    }
  }, []);


  // 2. Main Send Message Handler (MODIFIED to accept isVoiceInput flag)
  const sendMessage = useCallback(async (messageText: string = input, isVoiceInput: boolean = false) => {
    if (!messageText.trim() || !user) return;

    const userMessage: ChatMessageType = {
      id: Date.now().toString(),
      text: messageText,
      isUser: true,
      timestamp: new Date(),
    };

    setMessages((prev) => [...prev, userMessage]);
    
    // Clear input only if the message came from the text box
    if (!isVoiceInput) {
      setInput('');
    }

    // Always cancel existing TTS before sending a new message
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel();
    }
    
    setLoading(true);

    try {
      const response = await chatAPI.predict(user.user_id, messageText, sessionId);
      
      let botResponseText = "Thank you for sharing. I'm here to support you.";
      if (response.suggestion && response.suggestion.length > 0) {
        botResponseText = response.suggestion.join('\n\n');
      }

      const botMessage: ChatMessageType = {
        id: (Date.now() + 1).toString(),
        text: botResponseText,
        isUser: false,
        timestamp: new Date(),
        session_id: response.session_id,
      };

      if (response.session_id && response.session_id !== sessionId) {
        setSessionId(response.session_id);
        if (!sessionId) {
          setCurrentSessionStart(new Date());
        }
      }

      setMessages((prev) => [...prev, botMessage]);
      
      // CONDITIONAL TTS: Only speak the response if the input was from the voice button
      if (isVoiceInput) {
        speakResponse(botResponseText);
      }

    } catch (error) {
      console.error('Chat error:', error);
      const errorMessage: ChatMessageType = {
        id: (Date.now() + 1).toString(),
        text: "I'm sorry, I encountered an error. Please try again.",
        isUser: false,
        timestamp: new Date(),
      };
      setMessages((prev) => [...prev, errorMessage]);
    } finally {
      setLoading(false);
    }
  }, [input, user, sessionId, speakResponse]);


  // 3. Voice Recording Handler (MODIFIED to handle errors gracefully)
  const toggleRecording = useCallback(() => {
    const SpeechRecognition = (window as any).SpeechRecognition || (window as any).webkitSpeechRecognition;

    if (!SpeechRecognition) {
      alert("Speech recognition is not supported in your browser. Please use a compatible browser like Chrome.");
      return;
    }

    if (isRecording) {
      // If recording, click the button to stop it.
      // We rely on recognition.onend to set isRecording to false.
      recognitionRef.current?.stop();
      // IMPORTANT: Don't set setIsRecording(false) here, let the event handler manage it.
    } else {
      if ('speechSynthesis' in window && window.speechSynthesis.speaking) {
        window.speechSynthesis.cancel();
      }

      const recognition = new SpeechRecognition();
      recognition.interimResults = false;
      recognition.continuous = false;
      recognition.lang = 'en-US'; 
      recognitionRef.current = recognition;

      recognition.onstart = () => {
        setIsRecording(true);
      };

      recognition.onresult = (event: any) => {
        const transcript = event.results[0][0].transcript;
        // Pass isVoiceInput: true
        sendMessage(transcript, true);
      };

      recognition.onerror = (event: any) => {
        console.error('Speech recognition error:', event.error);
        setIsRecording(false); // Ensure recording state is reset on error
        
        // Suppress the 'aborted' error message if it was an internal stop or no speech detected
        if (event.error !== 'aborted' && event.error !== 'no-speech') {
          const errorMessage: ChatMessageType = {
            id: (Date.now() + 1).toString(),
            text: `Voice input failed. Error: ${event.error}.`,
            isUser: false,
            timestamp: new Date(),
          };
          setMessages((prev) => [...prev, errorMessage]);
        }
      };

      recognition.onend = () => {
        setIsRecording(false); // Ensure recording state is always reset when recognition stops
      };

      recognition.start();
    }
  }, [isRecording, sendMessage]);


  // 4. Start New Session (Unchanged)
  const startNewSession = useCallback(() => {
    // Clear current session
    setSessionId('');
    setCurrentSessionStart(null);
    // Clear messages for a fresh start
    setMessages([]);
    
    // Show notification about new session
    const newSessionMessage: ChatMessageType = {
      id: Date.now().toString(),
      text: "Started a new conversation session. How can I help you today?",
      isUser: false,
      timestamp: new Date(),
    };
    setMessages((prev) => [...prev, newSessionMessage]);
  }, []);


  // --- HELPER FUNCTIONS & EFFECTS (Minor change to handleKeyPress) ---

  const scrollToBottom = () => {
    viewport.current?.scrollTo({ top: viewport.current.scrollHeight, behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  // ... localStorage effects (Unchanged) ...
  useEffect(() => {
    const savedSessionId = localStorage.getItem('currentSessionId');
    const savedSessionStart = localStorage.getItem('currentSessionStart');
    
    if (savedSessionId) {
      setSessionId(savedSessionId);
    }
    if (savedSessionStart) {
      setCurrentSessionStart(new Date(savedSessionStart));
    }
  }, []);

  useEffect(() => {
    if (sessionId) {
      localStorage.setItem('currentSessionId', sessionId);
    } else {
      localStorage.removeItem('currentSessionId');
    }
    
    if (currentSessionStart) {
      localStorage.setItem('currentSessionStart', currentSessionStart.toISOString());
    } else {
      localStorage.removeItem('currentSessionStart');
    }
  }, [sessionId, currentSessionStart]);

  const handleKeyPress = (event: React.KeyboardEvent) => {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      sendMessage(input, false); // Explicitly send text input with isVoiceInput: false
    }
  };

  const getSessionDuration = () => {
    if (!currentSessionStart) return null;
    
    const now = new Date();
    const diffMs = now.getTime() - currentSessionStart.getTime();
    const diffMins = Math.floor(diffMs / 60000);
    
    if (diffMins < 1) return 'Just started';
    return `${diffMins} min${diffMins > 1 ? 's' : ''}`;
  };


  // --- JSX RENDERING (Minor change to ActionIcon onClick) ---

  return (
    <Container size="lg" p={0} style={{ height: 'calc(100vh - 140px)' }}>
      <Paper withBorder style={{ height: '100%', display: 'flex', flexDirection: 'column' }}>
        {/* Session Header - Unchanged */}
        {(sessionId || currentSessionStart) && (
          <Group position="apart" p="md" style={{ borderBottom: '1px solid var(--mantine-color-gray-3)' }}>
            <Group spacing="xs">
              <Badge variant="light" color="blue">
                Active Session
              </Badge>
              {currentSessionStart && (
                <Text size="sm" color="dimmed">
                  Started {getSessionDuration()} ago
                </Text>
              )}
            </Group>
            <Tooltip label="Start new conversation session" withArrow>
              <Button
                leftIcon={<IconRefresh size="1rem" />}
                variant="light"
                color="blue"
                size="sm"
                onClick={startNewSession}
              >
                New Session
              </Button>
            </Tooltip>
          </Group>
        )}

        {/* Chat Messages Area - Unchanged */}
        <ScrollArea
          viewportRef={viewport}
          p="md"
          style={{ flex: 1 }}
          offsetScrollbars
        >
          <AnimatePresence>
            {messages.map((message) => (
              <ChatMessage key={message.id} message={message} />
            ))}
          </AnimatePresence>
          {loading && (
            <Group position="left" mb="md">
              <Avatar color="blue" radius="xl">AI</Avatar>
              <Loader size="sm" />
            </Group>
          )}
        </ScrollArea>

        {/* Input Area */}
        <Group p="md" style={{ borderTop: '1px solid var(--mantine-color-gray-3)' }}>
          <TextInput
            placeholder="Share your thoughts..."
            value={input}
            onChange={(event) => setInput(event.currentTarget.value)}
            onKeyPress={handleKeyPress}
            style={{ flex: 1 }}
            radius="md"
            size="md"
            disabled={loading || isRecording}
          />
          <ActionIcon
            size="lg"
            radius="md"
            variant="filled"
            color="blue"
            onClick={() => sendMessage(input, false)} // Explicitly setting isVoiceInput to false
            disabled={loading || !input.trim() || isRecording}
          >
            <IconSend size="1rem" />
          </ActionIcon>
          <Tooltip
            label={isRecording ? 'Click to stop recording' : 'Click to start voice input'}
            withArrow
          >
            <Button
              leftIcon={isRecording ? <IconSquare size="1rem" /> : <IconMicrophone size="1rem" />}
              variant={isRecording ? 'filled' : 'light'}
              color={isRecording ? 'red' : 'blue'}
              radius="md"
              size="md"
              onClick={toggleRecording}
              disabled={loading}
              style={isRecording ? { animation: 'pulse 1s infinite', backgroundColor: theme.colors.red[6] } : {}}
            >
              {isRecording ? 'Recording...' : 'Voice'}
            </Button>
          </Tooltip>
        </Group>
      </Paper>
      {/* Add pulse animation style for recording indicator */}
      <style>
        {`
          @keyframes pulse {
            0% { box-shadow: 0 0 0 0 rgba(255, 0, 0, 0.4); }
            70% { box-shadow: 0 0 0 10px rgba(255, 0, 0, 0); }
            100% { box-shadow: 0 0 0 0 rgba(255, 0, 0, 0); }
          }
        `}
      </style>
    </Container>
  );
};

export default Chat;

