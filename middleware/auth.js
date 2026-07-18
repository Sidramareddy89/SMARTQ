const jwt = require('jsonwebtoken');
const Business = require('../models/Business');
const Customer = require('../models/Customer');

// Protect routes - verify JWT token
const protect = async (req, res, next) => {
  let token;
  
  if (req.headers.authorization && req.headers.authorization.startsWith('Bearer')) {
    try {
      // Get token from header
      token = req.headers.authorization.split(' ')[1];
      
      // Verify token
      const decoded = jwt.verify(token, process.env.JWT_SECRET || 'secret123');
      
      // Determine if token belongs to business or customer
      if (decoded.type === 'business') {
        req.business = await Business.findById(decoded.id).select('-password');
        req.userType = 'business';
        if (!req.business) throw new Error('Business not found');
      } else if (decoded.type === 'customer') {
        req.customer = await Customer.findById(decoded.id).select('-password');
        req.userType = 'customer';
        if (!req.customer) throw new Error('Customer not found');
      } else {
        throw new Error('Invalid token type');
      }
      
      next();
    } catch (error) {
      console.error(error);
      return res.status(401).json({
        success: false,
        message: 'Not authorized, token failed'
      });
    }
  }
  
  if (!token) {
    return res.status(401).json({
      success: false,
      message: 'Not authorized, no token provided'
    });
  }
};

// Grant access to specific roles/types
const authorize = (...roles) => {
  return (req, res, next) => {
    if (!roles.includes(req.userType)) {
      return res.status(403).json({
        success: false,
        message: `User type ${req.userType} is not authorized to access this route`
      });
    }
    next();
  };
};

module.exports = { protect, authorize };