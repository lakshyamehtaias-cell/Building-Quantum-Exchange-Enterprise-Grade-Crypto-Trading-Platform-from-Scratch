package main

import (
	"testing"
	"time"
)

func TestOrderBook_AddAndMatch(t *testing.T) {
	ob := NewOrderBook()

	// 1. Place a Sell Order (Maker)
	sellOrder := Order{
		ID:        "sell-1",
		Type:      Sell,
		Price:     100.0,
		Quantity:  5.0,
		Timestamp: time.Now(),
	}
	ob.AddAndMatch(sellOrder)

	if len(ob.Asks) != 1 {
		t.Fatalf("Expected 1 ask in the book, got %d", len(ob.Asks))
	}
	if ob.Asks[0].Price != 100.0 {
		t.Errorf("Expected lowest ask to be 100.0, got %f", ob.Asks[0].Price)
	}

	// 2. Place a Buy Order that matches (Taker)
	buyOrder := Order{
		ID:        "buy-1",
		Type:      Buy,
		Price:     101.0, // Higher price matches
		Quantity:  3.0,
		Timestamp: time.Now(),
	}
	trades := ob.AddAndMatch(buyOrder)

	if len(trades) != 1 {
		t.Fatalf("Expected 1 matched trade, got %d", len(trades))
	}
	trade := trades[0]
	if trade.Price != 100.0 {
		t.Errorf("Expected trade price to be 100.0 (maker price), got %f", trade.Price)
	}
	if trade.Quantity != 3.0 {
		t.Errorf("Expected trade quantity to be 3.0, got %f", trade.Quantity)
	}

	// Check if book ask was updated
	if len(ob.Asks) != 1 {
		t.Fatalf("Expected 1 ask left in the book, got %d", len(ob.Asks))
	}
	if ob.Asks[0].Quantity != 2.0 {
		t.Errorf("Expected remaining ask quantity to be 2.0, got %f", ob.Asks[0].Quantity)
	}
}

func TestOrderBook_CompleteFill(t *testing.T) {
	ob := NewOrderBook()

	// Maker Buy Order
	ob.AddAndMatch(Order{
		ID:        "buy-maker",
		Type:      Buy,
		Price:     50.0,
		Quantity:  10.0,
		Timestamp: time.Now(),
	})

	// Taker Sell Order (fills completely)
	trades := ob.AddAndMatch(Order{
		ID:        "sell-taker",
		Type:      Sell,
		Price:     50.0,
		Quantity:  12.0,
		Timestamp: time.Now(),
	})

	if len(trades) != 1 {
		t.Fatalf("Expected 1 match, got %d", len(trades))
	}
	if trades[0].Quantity != 10.0 {
		t.Errorf("Expected quantity filled 10.0, got %f", trades[0].Quantity)
	}

	// The maker buy order is completely filled and removed
	if len(ob.Bids) != 0 {
		t.Errorf("Expected 0 bids left, got %d", len(ob.Bids))
	}

	// The remaining taker sell order is placed on the book as ask
	if len(ob.Asks) != 1 {
		t.Fatalf("Expected 1 ask remaining, got %d", len(ob.Asks))
	}
	if ob.Asks[0].Quantity != 2.0 {
		t.Errorf("Expected remaining ask quantity to be 2.0, got %f", ob.Asks[0].Quantity)
	}
}
