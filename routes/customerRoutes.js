const express = require('express');
const bcrypt = require('bcryptjs');
const jwt = require('jsonwebtoken');
const Customer = require('../models/Customer');
const { protect } = require('../middleware/auth');
const { validateEmail, validatePassword, sanitizeInput } = require('../utils/validation');

const router = express.Router();

// @route   POST /api/customer/register
router.post('/register', async (req, res) => {
  try {
    const { firstName, lastName, email, phone, accountType, newsletterOpt, password } = req.body;

    const sanitizedEmail = email.toLowerCase().trim();
    if (!firstName || !email || !password) {
      return res.status(400).json({ success: false, message: 'Missing required fields' });
    }

    if (!validateEmail(sanitizedEmail)) {
      return res.status(400).json({ success: false, message: 'Invalid email' });
    }

    const existingCustomer = await Customer.findOne({ email: sanitizedEmail });
    if (existingCustomer) {
      return res.status(400).json({ success: false, message: 'Email already exists' });
    }

    const salt = await bcrypt.genSalt(10);
    const hashedPassword = await bcrypt.hash(password, salt);

    const customer = await Customer.create({
      firstName: sanitizeInput(firstName),
      lastName: sanitizeInput(lastName),
      email: sanitizedEmail,
      phone,
      accountType,
      newsletterOpt,
      password: hashedPassword
    });

    const token = jwt.sign(
      { id: customer._id, email: customer.email, type: 'customer' },
      process.env.JWT_SECRET || 'secret123',
      { expiresIn: '30d' }
    );

    const customerData = customer.toObject();
    delete customerData.password;

    res.status(201).json({ success: true, message: 'Customer registered successfully', token, customer: customerData });
  } catch (error) {
    console.error('Customer registration error:', error);
    res.status(500).json({ success: false, message: 'Server error during registration' });
  }
});

// @route   POST /api/customer/login
router.post('/login', async (req, res) => {
  try {
    const { email, password } = req.body;

    if (!email || !password) {
      return res.status(400).json({ success: false, message: 'Provide email and password' });
    }

    const customer = await Customer.findOne({ email: email.toLowerCase() }).select('+password');
    if (!customer || !(await bcrypt.compare(password, customer.password))) {
      return res.status(401).json({ success: false, message: 'Invalid credentials' });
    }

    const token = jwt.sign(
      { id: customer._id, email: customer.email, type: 'customer' },
      process.env.JWT_SECRET || 'secret123',
      { expiresIn: '30d' }
    );

    const customerData = customer.toObject();
    delete customerData.password;

    res.json({ success: true, message: 'Login successful', token, customer: customerData });
  } catch (error) {
    console.error('Customer login error:', error);
    res.status(500).json({ success: false, message: 'Server error during login' });
  }
});

// @route   GET /api/customer/profile
router.get('/profile', protect, async (req, res) => {
  try {
    res.json({ success: true, customer: req.customer });
  } catch (error) {
    res.status(500).json({ success: false, message: 'Error fetching profile' });
  }
});

module.exports = router;
