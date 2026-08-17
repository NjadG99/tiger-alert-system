import { defineEventHandler, readBody, createError } from 'h3';
import { findRangerById, verifyPassword, updateLastLogin } from '@/lib/db';

export default defineEventHandler(async (event) => {
  try {
    const body = await readBody(event);
    const { rangerId, password } = body;

    // Validate input
    if (!rangerId || !password) {
      throw createError({
        statusCode: 400,
        statusMessage: 'Ranger ID and password are required'
      });
    }

    // Find ranger by ID
    const ranger = await findRangerById(rangerId.trim());
    if (!ranger) {
      throw createError({
        statusCode: 401,
        statusMessage: 'Invalid ranger ID or password'
      });
    }

    // Verify password
    const isValidPassword = await verifyPassword(password, ranger.password_hash);
    if (!isValidPassword) {
      throw createError({
        statusCode: 401,
        statusMessage: 'Invalid ranger ID or password'
      });
    }

    // Update last login timestamp
    await updateLastLogin(rangerId);

    // In a real implementation, we would create a JWT token or session here
    // For now, we'll return the ranger info (excluding password hash)
    const { password_hash, ...rangerWithoutPassword } = ranger;

    return {
      success: true,
      data: {
        ranger: rangerWithoutPassword,
        // In a real app, this would be a JWT token
        token: `demo-token-${ranger.id}-${Date.now()}`
      }
    };
  } catch (error: any) {
    if (error.statusCode) {
      throw error;
    }
    console.error('Login error:', error);
    throw createError({
      statusCode: 500,
      statusMessage: 'Internal server error during login'
    });
  }
});