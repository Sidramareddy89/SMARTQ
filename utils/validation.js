// Email validation
const validateEmail = (email) => {
  const re = /^\w+([.-]?\w+)*@\w+([.-]?\w+)*(\.\w{2,3})+$/;
  return re.test(email);
};

// Phone validation
const validatePhone = (phone) => {
  if (!phone) return true; // Phone is optional
  const re = /^\+?[\d\s-]{10,}$/;
  return re.test(phone);
};

// Password strength validation
const validatePassword = (password) => {
  const minLength = 6;
  const hasNumber = /\d/;
  const hasLetter = /[a-zA-Z]/;
  
  if (password.length < minLength) {
    return { valid: false, message: 'Password must be at least 6 characters' };
  }
  if (!hasNumber.test(password)) {
    return { valid: false, message: 'Password must contain at least one number' };
  }
  if (!hasLetter.test(password)) {
    return { valid: false, message: 'Password must contain at least one letter' };
  }
  
  return { valid: true, message: 'Password is valid' };
};

// Sanitize input
const sanitizeInput = (input) => {
  if (typeof input !== 'string') return input;
  return input.trim().replace(/[<>]/g, '');
};

module.exports = {
  validateEmail,
  validatePhone,
  validatePassword,
  sanitizeInput
};