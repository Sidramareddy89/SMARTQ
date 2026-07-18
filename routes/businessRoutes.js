const express = require('express');
const bcrypt = require('bcryptjs');
const jwt = require('jsonwebtoken');
const crypto = require('crypto');
const Business = require('../models/Business');
const { protect } = require('../middleware/auth');
const { validateEmail, validatePhone, validatePassword, sanitizeInput } = require('../utils/validation');

const router = express.Router();

// @route   POST /api/business/register
// @desc    Register a new business
// @access  Public
router.post('/register', async (req, res) => {
  try {
    const {
      fullName,
      businessName,
      email,
      phone,
      category,
      yearEstablished,
      operatingHours,
      location,
      bio,
      password,
      services
    } = req.body;

    // Sanitize inputs
    const sanitizedFullName = sanitizeInput(fullName);
    const sanitizedBusinessName = sanitizeInput(businessName);
    const sanitizedEmail = email.toLowerCase().trim();
    const sanitizedLocation = location ? sanitizeInput(location) : '';
    const sanitizedBio = bio ? sanitizeInput(bio) : '';

    // Validation
    if (!sanitizedFullName || !sanitizedBusinessName || !sanitizedEmail || !category || !operatingHours) {
      return res.status(400).json({
        success: false,
        message: 'Please provide all required fields: fullName, businessName, email, category, operatingHours, password'
      });
    }

    if (!validateEmail(sanitizedEmail)) {
      return res.status(400).json({
        success: false,
        message: 'Please provide a valid email address'
      });
    }

    if (phone && !validatePhone(phone)) {
      return res.status(400).json({
        success: false,
        message: 'Please provide a valid phone number'
      });
    }

    const passwordValidation = validatePassword(password);
    if (!passwordValidation.valid) {
      return res.status(400).json({
        success: false,
        message: passwordValidation.message
      });
    }

    // Check if business already exists
    const existingBusiness = await Business.findOne({
      $or: [{ email: sanitizedEmail }, { businessName: sanitizedBusinessName }]
    });

    if (existingBusiness) {
      return res.status(400).json({
        success: false,
        message: existingBusiness.email === sanitizedEmail 
          ? 'Email already registered' 
          : 'Business name already taken'
      });
    }

    // Hash password
    const salt = await bcrypt.genSalt(10);
    const hashedPassword = await bcrypt.hash(password, salt);

    // Generate email verification token
    const verificationToken = crypto.randomBytes(32).toString('hex');
    const emailVerificationExpires = Date.now() + 24 * 60 * 60 * 1000; // 24 hours

    // Create business
    const business = await Business.create({
      fullName: sanitizedFullName,
      businessName: sanitizedBusinessName,
      email: sanitizedEmail,
      phone: phone || '',
      category,
      yearEstablished: yearEstablished || null,
      operatingHours,
      location: sanitizedLocation,
      bio: sanitizedBio,
      password: hashedPassword,
      services: Array.isArray(services) ? services : [],
      verificationToken,
      emailVerificationExpires
    });

    // Create JWT token
    const token = jwt.sign(
      { id: business._id, email: business.email, type: 'business' },
      process.env.JWT_SECRET,
      { expiresIn: '30d' }
    );

    // Remove password from response
    const businessData = business.toObject();
    delete businessData.password;
    delete businessData.verificationToken;
    delete businessData.emailVerificationExpires;

    // Send verification email (optional - implement with nodemailer)
    // await sendVerificationEmail(business.email, verificationToken);

    res.status(201).json({
      success: true,
      message: 'Business registered successfully! Please verify your email.',
      token,
      business: businessData
    });

  } catch (error) {
    console.error('Registration error:', error);
    
    // Handle duplicate key error
    if (error.code === 11000) {
      return res.status(400).json({
        success: false,
        message: 'Email or business name already exists'
      });
    }

    res.status(500).json({
      success: false,
      message: 'Server error during registration',
      error: process.env.NODE_ENV === 'development' ? error.message : undefined
    });
  }
});

// @route   POST /api/business/login
// @desc    Login business user
// @access  Public
router.post('/login', async (req, res) => {
  try {
    const { email, password } = req.body;

    if (!email || !password) {
      return res.status(400).json({
        success: false,
        message: 'Please provide email and password'
      });
    }

    // Find business with password field
    const business = await Business.findOne({ email: email.toLowerCase() }).select('+password');

    if (!business) {
      return res.status(401).json({
        success: false,
        message: 'Invalid credentials'
      });
    }

    // Check password
    const isPasswordMatch = await bcrypt.compare(password, business.password);

    if (!isPasswordMatch) {
      return res.status(401).json({
        success: false,
        message: 'Invalid credentials'
      });
    }

    // Create JWT token
    const token = jwt.sign(
      { id: business._id, email: business.email, type: 'business' },
      process.env.JWT_SECRET,
      { expiresIn: '30d' }
    );

    // Update last login (optional field - add to schema if needed)
    business.lastLogin = Date.now();
    await business.save();

    res.json({
      success: true,
      message: 'Login successful',
      token,
      business: business.getPublicProfile()
    });

  } catch (error) {
    console.error('Login error:', error);
    res.status(500).json({
      success: false,
      message: 'Server error during login'
    });
  }
});

// @route   GET /api/business/profile
// @desc    Get business profile (protected)
// @access  Private
router.get('/profile', protect, async (req, res) => {
  try {
    const business = await Business.findById(req.business._id);
    
    res.json({
      success: true,
      business: business.getPublicProfile()
    });
  } catch (error) {
    console.error('Profile fetch error:', error);
    res.status(500).json({
      success: false,
      message: 'Error fetching profile'
    });
  }
});

// @route   GET /api/business/all
// @desc    Get all businesses for customer portal
// @access  Public
router.get('/all', async (req, res) => {
  try {
    const businesses = await Business.find({}).select('businessName fullName operatingHours category address location rating services');
    
    // Format them for the frontend
    const formattedBusinesses = businesses.map(b => ({
      id: b._id,
      name: b.businessName,
      owner: b.fullName || 'Not specified',
      hours: b.operatingHours || '9:00 AM - 6:00 PM',
      category: b.category,
      address: b.location || 'Bengaluru',
      distance: '1.0 km', // Dummy for now
      rating: b.rating || 4.5,
      services: b.services || [
        { id: 's_default1', name: 'General Consultation', price: 500, duration: 30 }
      ]
    }));

    res.json({ success: true, businesses: formattedBusinesses });
  } catch (error) {
    console.error('Fetch all businesses error:', error);
    res.status(500).json({ success: false, message: 'Error fetching businesses' });
  }
});

// @route   PUT /api/business/profile
// @desc    Update business profile
// @access  Private
router.put('/profile', protect, async (req, res) => {
  try {
    const allowedUpdates = [
      'fullName', 'phone', 'operatingHours', 'location', 'bio', 'yearEstablished'
    ];
    
    const updates = {};
    allowedUpdates.forEach(field => {
      if (req.body[field] !== undefined) {
        updates[field] = sanitizeInput(req.body[field]);
      }
    });

    const business = await Business.findByIdAndUpdate(
      req.business._id,
      { $set: updates, updatedAt: Date.now() },
      { new: true, runValidators: true }
    );

    res.json({
      success: true,
      message: 'Profile updated successfully',
      business: business.getPublicProfile()
    });
  } catch (error) {
    console.error('Profile update error:', error);
    res.status(500).json({
      success: false,
      message: 'Error updating profile'
    });
  }
});

// @route   GET /api/business/analytics
// @desc    Get business analytics
// @access  Private
router.get('/analytics', protect, async (req, res) => {
  try {
    const business = await Business.findById(req.business._id);
    
    const analyticsData = {
      totalBookings: business.analytics.totalBookings,
      totalRevenue: business.analytics.totalRevenue,
      averageRating: business.analytics.averageRating,
      profileViews: business.analytics.profileViews,
      categoryInsights: {
        category: business.category,
        marketShare: '15%', // This would come from aggregated data
        growthRate: '+28%'
      },
      peakHours: {
        morning: '8:00 AM - 11:00 AM',
        forecast: 'High demand expected'
      }
    };
    
    res.json({
      success: true,
      analytics: analyticsData
    });
  } catch (error) {
    console.error('Analytics error:', error);
    res.status(500).json({
      success: false,
      message: 'Error fetching analytics'
    });
  }
});

// @route   POST /api/business/change-password
// @desc    Change business password
// @access  Private
router.post('/change-password', protect, async (req, res) => {
  try {
    const { currentPassword, newPassword } = req.body;
    
    if (!currentPassword || !newPassword) {
      return res.status(400).json({
        success: false,
        message: 'Please provide current and new password'
      });
    }
    
    const business = await Business.findById(req.business._id).select('+password');
    const isMatch = await bcrypt.compare(currentPassword, business.password);
    
    if (!isMatch) {
      return res.status(401).json({
        success: false,
        message: 'Current password is incorrect'
      });
    }
    
    const passwordValidation = validatePassword(newPassword);
    if (!passwordValidation.valid) {
      return res.status(400).json({
        success: false,
        message: passwordValidation.message
      });
    }
    
    const salt = await bcrypt.genSalt(10);
    business.password = await bcrypt.hash(newPassword, salt);
    await business.save();
    
    res.json({
      success: true,
      message: 'Password changed successfully'
    });
  } catch (error) {
    console.error('Password change error:', error);
    res.status(500).json({
      success: false,
      message: 'Error changing password'
    });
  }
});

// @route   DELETE /api/business/deactivate
// @desc    Deactivate business account
// @access  Private
router.delete('/deactivate', protect, async (req, res) => {
  try {
    await Business.findByIdAndDelete(req.business._id);
    
    res.json({
      success: true,
      message: 'Business account deactivated successfully'
    });
  } catch (error) {
    console.error('Deactivation error:', error);
    res.status(500).json({
      success: false,
      message: 'Error deactivating account'
    });
  }
});

module.exports = router;