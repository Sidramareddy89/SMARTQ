const express = require('express');
const Booking = require('../models/Booking');
const { protect } = require('../middleware/auth');

const router = express.Router();

// @route   POST /api/booking/create
// @desc    Create a new booking (Customers only)
router.post('/create', protect, async (req, res) => {
  try {
    if (req.userType !== 'customer') {
      return res.status(403).json({ success: false, message: 'Only customers can book seats' });
    }

    const { businessId, bookingDate, timeSlot, notes } = req.body;

    if (!businessId || !bookingDate || !timeSlot) {
      return res.status(400).json({ success: false, message: 'Missing required booking details' });
    }

    const booking = await Booking.create({
      customer: req.customer._id,
      business: businessId,
      bookingDate,
      timeSlot,
      notes
    });

    res.status(201).json({ success: true, message: 'Booking successful', booking });
  } catch (error) {
    console.error('Booking error:', error);
    if (error.name === 'CastError') {
      return res.status(400).json({ success: false, message: 'Invalid business ID. Please select a valid business.' });
    }
    if (error.name === 'ValidationError') {
      return res.status(400).json({ success: false, message: error.message });
    }
    res.status(500).json({ success: false, message: 'Error creating booking' });
  }
});

// @route   GET /api/booking/my-bookings
// @desc    Get bookings for logged-in customer
router.get('/my-bookings', protect, async (req, res) => {
  try {
    if (req.userType !== 'customer') {
      return res.status(403).json({ success: false, message: 'Not authorized' });
    }

    const bookings = await Booking.find({ customer: req.customer._id }).populate('business', 'businessName category location');
    res.json({ success: true, bookings });
  } catch (error) {
    console.error('Fetch bookings error:', error);
    res.status(500).json({ success: false, message: 'Error fetching bookings' });
  }
});

// @route   GET /api/booking/business/:businessId
// @desc    Get bookings for a specific business (Business owner only)
router.get('/business/:businessId', protect, async (req, res) => {
  try {
    if (req.userType !== 'business' || req.business._id.toString() !== req.params.businessId) {
      return res.status(403).json({ success: false, message: 'Not authorized to view these bookings' });
    }

    const bookings = await Booking.find({ business: req.params.businessId }).populate('customer', 'firstName lastName email phone');
    res.json({ success: true, bookings });
  } catch (error) {
    console.error('Fetch business bookings error:', error);
    res.status(500).json({ success: false, message: 'Error fetching bookings' });
  }
});

// @route   PUT /api/booking/update-status/:id
// @desc    Update booking status (Business owner only)
router.put('/update-status/:id', protect, async (req, res) => {
  try {
    if (req.userType !== 'business') {
      return res.status(403).json({ success: false, message: 'Only businesses can update status' });
    }

    const { status } = req.body;
    const booking = await Booking.findById(req.params.id);

    if (!booking) {
      return res.status(404).json({ success: false, message: 'Booking not found' });
    }

    if (booking.business.toString() !== req.business._id.toString()) {
      return res.status(403).json({ success: false, message: 'Not authorized for this booking' });
    }

    booking.status = status;
    await booking.save();

    res.json({ success: true, message: 'Booking status updated', booking });
  } catch (error) {
    console.error('Update booking status error:', error);
    res.status(500).json({ success: false, message: 'Error updating booking' });
  }
});

module.exports = router;
