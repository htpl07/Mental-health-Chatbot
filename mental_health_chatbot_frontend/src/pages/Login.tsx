import React, { useState } from 'react';
import {
  Paper,
  TextInput,
  PasswordInput,
  Button,
  Text,
  Container,
  Title,
  Anchor,
  Stack,
  LoadingOverlay,
} from '@mantine/core';
import { useNavigate, Link } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { notifications } from '@mantine/notifications';

const Login: React.FC = () => {
  const [credentials, setCredentials] = useState({ username: '', password: '' });
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setLoading(true);

    try {
      await login(credentials.username, credentials.password);
      notifications.show({
        title: 'Welcome back!',
        message: 'You have successfully logged in.',
        color: 'green',
      });
      navigate('/chat');
    } catch (error) {
      notifications.show({
        title: 'Login failed',
        message: 'Please check your credentials and try again.',
        color: 'red',
      });
    } finally {
      setLoading(false);
    }
  };

  return (
    <Container size={420} my={40}>
      <Title
        align="center"
        sx={(theme) => ({
          fontFamily: `Greycliff CF, ${theme.fontFamily}`,
          fontWeight: 900,
          color: theme.colorScheme === 'dark' ? theme.colors.therapeutic[0] : theme.colors.therapeutic[6],
        })}
      >
        Welcome to MindCare
      </Title>
      <Text color="dimmed" size="sm" align="center" mt={5}>
        Don't have an account?{' '}
        <Link to="/signup">
          <Anchor size="sm" component="button">
            Create account
          </Anchor>
        </Link>
      </Text>

      <Paper withBorder shadow="md" p={30} mt={30} radius="md" pos="relative">
        <LoadingOverlay visible={loading} />
        <form onSubmit={handleSubmit}>
          <Stack>
            <TextInput
              label="Username"
              placeholder="Your username"
              required
              value={credentials.username}
              onChange={(event) =>
                setCredentials({ ...credentials, username: event.currentTarget.value })
              }
              radius="md"
            />
            <PasswordInput
              label="Password"
              placeholder="Your password"
              required
              value={credentials.password}
              onChange={(event) =>
                setCredentials({ ...credentials, password: event.currentTarget.value })
              }
              radius="md"
            />
            <Button type="submit" fullWidth mt="xl" radius="md" size="md">
              Sign in
            </Button>
          </Stack>
        </form>
      </Paper>
    </Container>
  );
};

export default Login;