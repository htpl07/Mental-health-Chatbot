

import React, { useState } from 'react';
import {
  AppShell,
  Navbar,
  Header,
  Text,
  Group,
  ActionIcon,
  useMantineColorScheme,
  Burger,
  NavLink,
} from '@mantine/core';
import { IconSun, IconMoon, IconMessage, IconHistory, IconChartBar } from '@tabler/icons-react';
import { useAuth } from '../../contexts/AuthContext';
import { useNavigate, useLocation } from 'react-router-dom';

interface LayoutProps {
  children: React.ReactNode;
}

const Layout: React.FC<LayoutProps> = ({ children }) => {
  const { colorScheme, toggleColorScheme } = useMantineColorScheme();
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const [opened, setOpened] = useState(false);

  const navItems = [
    { icon: IconMessage, label: 'Chat', path: '/chat' },
    { icon: IconHistory, label: 'History', path: '/history' },
    { icon: IconChartBar, label: 'Trends', path: '/trends' },
  ];

  return (
    <AppShell
      padding="md"
      navbar={
        <Navbar width={{ base: 250 }} p="md" hiddenBreakpoint="sm" hidden={!opened}>
          <Navbar.Section grow>
            {navItems.map((item) => (
              <NavLink
                key={item.path}
                icon={<item.icon size="1rem" />}
                label={item.label}
                active={location.pathname === item.path}
                onClick={() => {
                  navigate(item.path);
                  setOpened(false);
                }}
                styles={(theme) => ({
                  root: {
                    borderRadius: theme.radius.md,
                    marginBottom: theme.spacing.xs,
                  },
                })}
              />
            ))}
          </Navbar.Section>
          <Navbar.Section>
            <NavLink
              label="Logout"
              onClick={logout}
              styles={(theme) => ({
                root: {
                  borderRadius: theme.radius.md,
                  color: theme.colors.red[6],
                },
              })}
            />
          </Navbar.Section>
        </Navbar>
      }
      header={
        <Header height={70} p="md">
          <Group position="apart">
            <Group>
              <Burger
                opened={opened}
                onClick={() => setOpened((o) => !o)}
                size="sm"
                mr="xl"
              />
              <Text size="xl" weight={700}>
                MindCare
              </Text>
            </Group>
            <Group>
              <Text>Welcome, {user?.username}</Text>
              <ActionIcon
                variant="default"
                onClick={() => toggleColorScheme()}
                size={30}
              >
                {colorScheme === 'dark' ? <IconSun size="1rem" /> : <IconMoon size="1rem" />}
              </ActionIcon>
            </Group>
          </Group>
        </Header>
      }
      styles={(theme) => ({
        main: {
          backgroundColor:
            theme.colorScheme === 'dark' ? theme.colors.dark[8] : theme.colors.gray[0],
        },
      })}
    >
      {children}
    </AppShell>
  );
};

export default Layout;
