import React, { useState } from 'react'
import { Form, Button } from 'react-bootstrap'
import { useDispatch, useSelector } from 'react-redux'
import FormContainer from '../components/FormContainer'
import CheckoutSteps from '../components/CheckoutSteps'
import { savePaymentMethod } from '../actions/cartActions'
import './PaymentScreen.css'

const PaymentScreen = ({ history }) => {
  const cart = useSelector((state) => state.cart)
  const { shippingAddress } = cart

  if (!shippingAddress.address) {
    history.push('/shipping')
  }

  const [paymentMethod, setPaymentMethod] = useState('PayPal')

  const dispatch = useDispatch()

  const submitHandler = (e) => {
    e.preventDefault()
    dispatch(savePaymentMethod(paymentMethod))
    history.push('/placeorder')
  }

  return (
    <FormContainer>
      <CheckoutSteps step1 step2 step3 />
      <div className='payment-screen'>
        <p className='payment-screen__eyebrow'>Checkout · Step 3</p>
        <h1>Payment Method</h1>
        <p className='payment-screen__lead'>
          Choose how you'll pay. You can change this before you place the order.
        </p>
        <Form onSubmit={submitHandler}>
          <Form.Group className='payment-screen__methods'>
            <Form.Label as='legend' className='payment-screen__legend'>
              Select Method
            </Form.Label>
            <div className='payment-screen__options'>
              <Form.Check
                type='radio'
                label='PayPal or Credit Card'
                id='PayPal'
                name='paymentMethod'
                value='PayPal'
                checked
                onChange={(e) => setPaymentMethod(e.target.value)}
              ></Form.Check>
              {/* <Form.Check
                type='radio'
                label='Stripe'
                id='Stripe'
                name='paymentMethod'
                value='Stripe'
                onChange={(e) => setPaymentMethod(e.target.value)}
              ></Form.Check> */}
            </div>
          </Form.Group>

          <Button
            type='submit'
            variant='primary'
            className='payment-screen__submit'
          >
            Continue
          </Button>
        </Form>
      </div>
    </FormContainer>
  )
}

export default PaymentScreen
