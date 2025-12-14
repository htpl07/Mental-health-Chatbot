import React, { useState, useEffect } from 'react';
import {
  Container,
  Paper,
  Title,
  Text,
  Group,
  Stack,
  Card,
  ScrollArea,
  LoadingOverlay,
  Alert,
} from '@mantine/core';
import { IconAlertCircle } from '@tabler/icons-react';
import { useAuth } from '../contexts/AuthContext';
import { historyAPI } from '../services/api';

// Define the actual API response structure based on your console logs
interface HistoryItem {
  convo_id: number;
  text: string; // This is the user input
  emotions: string;
  distortion: string;
  suggestion: string;
  timestamp?: string;
}

const History: React.FC = () => {
  const { user } = useAuth();
  const [history, setHistory] = useState<HistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const fetchHistory = async () => {
      if (!user) return;

      try {
        setLoading(true);
        setError(null);
        
        const data = await historyAPI.getHistory(user.user_id);
        
        // Map the actual API response to our display format
        const formattedData: HistoryItem[] = data.map((item: any, index) => ({
          convo_id: item.convo_id || index,
          text: item.text || 'No input',
          emotions: item.emotions || 'No emotion detected',
          distortion: item.distortion || 'No distortion detected',
          suggestion: item.suggestion || 'No suggestion available',
          timestamp: item.timestamp || new Date().toISOString(),
        }));
        
        setHistory(formattedData);
      } catch (error) {
        console.error('Failed to fetch history:', error);
        setError('Failed to load conversation history. Please try again later.');
      } finally {
        setLoading(false);
      }
    };

    fetchHistory();
  }, [user]);

  const formatDate = (dateString: string) => {
    try {
      return new Date(dateString).toLocaleDateString('en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
      });
    } catch (error) {
      return 'Invalid date';
    }
  };

  if (error) {
    return (
      <Container size="lg" p="md">
        <Alert icon={<IconAlertCircle size="1rem" />} title="Error" color="red">
          {error}
        </Alert>
      </Container>
    );
  }

  return (
    <Container size="lg" p="md">
      <Title mb="xl" order={2}>Conversation History</Title>
      
      <Paper withBorder p="md" radius="lg" pos="relative">
        <LoadingOverlay visible={loading} />
        
        {history.length === 0 && !loading ? (
          <Text color="dimmed" align="center" py="xl">
            No conversation history yet. Start chatting to see your history here.
          </Text>
        ) : (
          <ScrollArea style={{ height: 'calc(100vh - 200px)' }}>
            <Stack spacing="lg">
              {history.map((item) => (
                <Card key={item.convo_id} shadow="sm" p="lg" radius="lg" withBorder>
                  <Group position="apart" mb="xs">
                    <Text size="sm" color="dimmed">
                      {formatDate(item.timestamp || new Date().toISOString())}
                    </Text>
                  </Group>

                  <Stack spacing="md">
                    <div>
                      <Text size="sm" weight={500} color="blue">You:</Text>
                      <Text size="sm" style={{ lineHeight: 1.4 }}>
                        {item.text}
                      </Text>
                    </div>

                    <div>
                      <Text size="sm" weight={500} color="green">MindCare:</Text>
                      <Card shadow="xs" p="sm" radius="md" withBorder>
                        <Text size="sm" style={{ lineHeight: 1.4 }}>
                          {item.suggestion}
                        </Text>
                      </Card>
                    </div>
                  </Stack>
                </Card>
              ))}
            </Stack>
          </ScrollArea>
        )}
      </Paper>
    </Container>
  );
};

export default History;