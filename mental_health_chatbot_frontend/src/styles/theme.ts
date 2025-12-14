import { MantineThemeOverride } from '@mantine/core';

export const theme: MantineThemeOverride = {
  colorScheme: 'light',
  colors: {
    brand: [
      '#e6f7ff',
      '#bae7ff',
      '#91d5ff',
      '#69c0ff',
      '#40a9ff',
      '#1890ff',
      '#096dd9',
      '#0050b3',
      '#003a8c',
      '#002766',
    ],
    therapeutic: [
      '#f0f9ff', // Light blue
      '#e6f7ff', // Very light blue
      '#bae7ff', // Light mint
      '#87e8de', // Mint
      '#36cfc9', // Teal
      '#13c2c2', // Bright teal
      '#08979c', // Dark teal
      '#006d75', // Deep teal
      '#00474f', // Dark blue-teal
      '#002329', // Very dark
    ],
    calm: [
      '#f9f0ff', // Light lavender
      '#efdbff', // Very light purple
      '#d3adf7', // Light purple
      '#b37feb', // Lavender
      '#9254de', // Purple
      '#722ed1', // Bright purple
      '#531dab', // Dark purple
      '#391085', // Deep purple
      '#22075e', // Very dark purple
      '#120338', // Nearly black
    ],
  },
  primaryColor: 'therapeutic',
  primaryShade: 4,
  fontFamily: 'Inter, -apple-system, BlinkMacSystemFont, Segoe UI, Roboto, sans-serif',
  headings: {
    fontFamily: 'Inter, sans-serif',
    fontWeight: 600,
  },
  components: {
    Button: {
      defaultProps: {
        radius: 'md',
      },
    },
    Card: {
      defaultProps: {
        radius: 'lg',
        shadow: 'sm',
      },
    },
    Input: {
      defaultProps: {
        radius: 'md',
      },
    },
  },
};