import React, { useState, useEffect } from 'react';
import {
  Container,
  Grid,
  Paper,
  Title,
  Text,
  Card,
  Group,
  Stack,
  LoadingOverlay,
  Select,
} from '@mantine/core';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
} from 'recharts';
import { useAuth } from '../contexts/AuthContext';
import { trendsAPI } from '../services/api';

const COLORS = ['#0088FE', '#00C49F', '#FFBB28', '#FF8042', '#8884D8', '#82ca9d'];

interface TrendsData {
  window_days: number;
  current_period_counts: { [key: string]: number };
  previous_period_counts: { [key: string]: number };
  summary: string;
}

const Trends: React.FC = () => {
  const { user } = useAuth();
  const [trendsData, setTrendsData] = useState<TrendsData | null>(null);
  const [loading, setLoading] = useState(true);
  const [days, setDays] = useState('7');

  useEffect(() => {
    const fetchTrends = async () => {
      if (!user) return;

      try {
        setLoading(true);
        console.log('Fetching trends for user:', user.user_id, 'days:', days);
        
        const data = await trendsAPI.getTrends(user.user_id, parseInt(days));
        console.log('Trends API response:', data);
        
        setTrendsData(data);
      } catch (error) {
        console.error('Failed to fetch trends:', error);
      } finally {
        setLoading(false);
      }
    };

    fetchTrends();
  }, [user, days]);

  const prepareChartData = (emotions: { [key: string]: number }) => {
    return Object.entries(emotions).map(([emotion, count]) => ({
      emotion,
      count,
    }));
  };

  const currentPeriodData = trendsData ? prepareChartData(trendsData.current_period_counts) : [];
  const previousPeriodData = trendsData ? prepareChartData(trendsData.previous_period_counts) : [];

  return (
    <Container size="lg" p="md">
      <Group position="apart" mb="xl">
        <Title order={2}>Emotional Trends & Insights</Title>
        <Select
          label="Time Range"
          value={days}
          onChange={(value) => value && setDays(value)}
          data={[
            { value: '7', label: 'Last 7 days' },
            { value: '14', label: 'Last 14 days' },
            { value: '30', label: 'Last 30 days' },
          ]}
          style={{ width: 200 }}
        />
      </Group>

      <Grid gutter="lg">
        <Grid.Col md={6}>
          <Paper withBorder p="md" radius="lg" pos="relative" style={{ height: 400 }}>
            <LoadingOverlay visible={loading} />
            <Text size="lg" weight={600} mb="md">Current Period Emotions ({trendsData?.window_days || 0} days)</Text>
            {currentPeriodData.length > 0 ? (
              <ResponsiveContainer width="100%" height="90%">
                <BarChart data={currentPeriodData}>
                  <CartesianGrid strokeDasharray="3 3" />
                  <XAxis dataKey="emotion" />
                  <YAxis />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="count" fill="#8884d8" />
                </BarChart>
              </ResponsiveContainer>
            ) : (
              <Text color="dimmed" align="center" mt="xl">
                {loading ? 'Loading...' : 'No data available for this period'}
              </Text>
            )}
          </Paper>
        </Grid.Col>

        <Grid.Col md={6}>
          <Paper withBorder p="md" radius="lg" pos="relative" style={{ height: 400 }}>
            <LoadingOverlay visible={loading} />
            <Text size="lg" weight={600} mb="md">Previous Period Emotions</Text>
            {previousPeriodData.length > 0 ? (
              <ResponsiveContainer width="100%" height="90%">
                <PieChart>
                  <Pie
                    data={previousPeriodData}
                    cx="50%"
                    cy="50%"
                    labelLine={false}
                    label={({ emotion, count }) => `${emotion}: ${count}`}
                    outerRadius={80}
                    fill="#8884d8"
                    dataKey="count"
                  >
                    {previousPeriodData.map((entry, index) => (
                      <Cell key={`cell-${index}`} fill={COLORS[index % COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                </PieChart>
              </ResponsiveContainer>
            ) : (
              <Text color="dimmed" align="center" mt="xl">
                {loading ? 'Loading...' : 'No data available for previous period'}
              </Text>
            )}
          </Paper>
        </Grid.Col>

        {trendsData?.summary && (
          <Grid.Col span={12}>
            <Card shadow="sm" p="lg" radius="lg" withBorder>
              <Title order={3} mb="md">Summary & Insights</Title>
              <Text size="sm" style={{ lineHeight: 1.6 }}>
                {trendsData.summary}
              </Text>
            </Card>
          </Grid.Col>
        )}

        <Grid.Col md={6}>
          <Card withBorder p="md" radius="lg">
            <Text size="lg" weight={600} mb="sm">Current Period Summary</Text>
            {trendsData && (
              <Stack spacing="xs">
                <Text>Total Interactions: {Object.values(trendsData.current_period_counts).reduce((a, b) => a + b, 0)}</Text>
                <Text>Most Common Emotion: {
                  Object.entries(trendsData.current_period_counts)
                    .sort(([,a], [,b]) => b - a)[0]?.[0] || 'None'
                }</Text>
                <Text>Different Emotions: {Object.keys(trendsData.current_period_counts).length}</Text>
              </Stack>
            )}
          </Card>
        </Grid.Col>

        <Grid.Col md={6}>
          <Card withBorder p="md" radius="lg">
            <Text size="lg" weight={600} mb="sm">Previous Period Summary</Text>
            {trendsData && (
              <Stack spacing="xs">
                <Text>Total Interactions: {Object.values(trendsData.previous_period_counts).reduce((a, b) => a + b, 0)}</Text>
                <Text>Most Common Emotion: {
                  Object.entries(trendsData.previous_period_counts)
                    .sort(([,a], [,b]) => b - a)[0]?.[0] || 'None'
                }</Text>
                <Text>Different Emotions: {Object.keys(trendsData.previous_period_counts).length}</Text>
              </Stack>
            )}
          </Card>
        </Grid.Col>
      </Grid>
    </Container>
  );
};

export default Trends;