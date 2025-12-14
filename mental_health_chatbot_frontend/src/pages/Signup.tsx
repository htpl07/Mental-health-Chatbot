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

const Signup: React.FC = () => {
  const [credentials, setCredentials] = useState({
    username: '',
    email: '',
    password: '',
    confirmPassword: '',
  });
  const [loading, setLoading] = useState(false);
  const { signup } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    
    if (credentials.password !== credentials.confirmPassword) {
      notifications.show({
        title: 'Password mismatch',
        message: 'Passwords do not match.',
        color: 'red',
      });
      return;
    }

    setLoading(true);

    try {
      await signup(credentials.username, credentials.email, credentials.password);
      notifications.show({
        title: 'Account created!',
        message: 'Welcome to MindCare!',
        color: 'green',
      });
      navigate('/chat');
    } catch (error) {
      notifications.show({
        title: 'Signup failed',
        message: 'Please try again with different credentials.',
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
        Create Account
      </Title>
      <Text color="dimmed" size="sm" align="center" mt={5}>
        Already have an account?{' '}
        <Link to="/login">
          <Anchor size="sm" component="button">
            Sign in
          </Anchor>
        </Link>
      </Text>

      <Paper withBorder shadow="md" p={30} mt={30} radius="md" pos="relative">
        <LoadingOverlay visible={loading} />
        <form onSubmit={handleSubmit}>
          <Stack>
            <TextInput
              label="Username"
              placeholder="Choose a username"
              required
              value={credentials.username}
              onChange={(event) =>
                setCredentials({ ...credentials, username: event.currentTarget.value })
              }
              radius="md"
            />
            <TextInput
              label="Email"
              placeholder="your@email.com"
              required
              type="email"
              value={credentials.email}
              onChange={(event) =>
                setCredentials({ ...credentials, email: event.currentTarget.value })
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
            <PasswordInput
              label="Confirm Password"
              placeholder="Confirm your password"
              required
              value={credentials.confirmPassword}
              onChange={(event) =>
                setCredentials({ ...credentials, confirmPassword: event.currentTarget.value })
              }
              radius="md"
            />
            <Button type="submit" fullWidth mt="xl" radius="md" size="md">
              Create Account
            </Button>
          </Stack>
        </form>
      </Paper>
    </Container>
  );
};

export default Signup;