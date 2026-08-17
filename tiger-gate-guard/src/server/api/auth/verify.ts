import { defineEventHandler, getHeader } from 'h3';

export default defineEventHandler(async (event) => {
  // Get authorization header
  const authHeader = getHeader(event, 'authorization');

  if (!authHeader) {
    return false;
  }

  // Extract token from "Bearer <token>" format
  const token = authHeader.replace('Bearer ', '');

  // In a real implementation, we would verify the JWT token here
  // For now, we'll do a simple check - if token starts with "demo-token-" consider it valid
  return token.startsWith('demo-token-');
});