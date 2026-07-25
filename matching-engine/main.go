package main

import (
	"encoding/json"
	"fmt"
	"log"
	"net/http"
	"sort"
	"sync"
	"time"
)

// OrderType represents BUY or SELL
type OrderType string

const (
	Buy  OrderType = "BUY"
	Sell OrderType = "SELL"
)

// Order represents an order in the book
type Order struct {
	ID        string    `json:"id"`
	Type      OrderType `json:"type"`
	Price     float64   `json:"price"`
	Quantity  float64   `json:"quantity"`
	Timestamp time.Time `json:"timestamp"`
}

// Trade represents a matched trade
type Trade struct {
	BuyerOrderID  string    `json:"buyer_order_id"`
	SellerOrderID string    `json:"seller_order_id"`
	Price         float64   `json:"price"`
	Quantity      float64   `json:"quantity"`
	Timestamp     time.Time `json:"timestamp"`
}

// OrderBook represents the matching engine data structure
type OrderBook struct {
	mu     sync.Mutex
	Bids   []Order `json:"bids"`
	Asks   []Order `json:"asks"`
	Trades []Trade `json:"trades"`
}

// NewOrderBook initializes an empty order book
func NewOrderBook() *OrderBook {
	return &OrderBook{
		Bids:   make([]Order, 0),
		Asks:   make([]Order, 0),
		Trades: make([]Trade, 0),
	}
}

// AddAndMatch places an order and executes matches if possible (Price-Time Priority)
func (ob *OrderBook) AddAndMatch(order Order) []Trade {
	ob.mu.Lock()
	defer ob.mu.Unlock()

	var matchedTrades []Trade

	if order.Type == Buy {
		// Try to match with Asks (sorted ascending: index 0 is lowest ask)
		for i := 0; i < len(ob.Asks) && order.Quantity > 0; {
			ask := ob.Asks[i]
			if order.Price >= ask.Price {
				// We have a match!
				matchQty := order.Quantity
				if ask.Quantity < matchQty {
					matchQty = ask.Quantity
				}

				trade := Trade{
					BuyerOrderID:  order.ID,
					SellerOrderID: ask.ID,
					Price:         ask.Price, // matching happens at the maker's price
					Quantity:      matchQty,
					Timestamp:     time.Now(),
				}

				matchedTrades = append(matchedTrades, trade)
				ob.Trades = append(ob.Trades, trade)

				order.Quantity -= matchQty
				ob.Asks[i].Quantity -= matchQty

				if ob.Asks[i].Quantity == 0 {
					// Remove matched ask
					ob.Asks = append(ob.Asks[:i], ob.Asks[i+1:]...)
				} else {
					i++
				}
			} else {
				break
			}
		}

		// If quantity remains, add to Bids
		if order.Quantity > 0 {
			ob.Bids = append(ob.Bids, order)
			// Sort bids descending (highest bid first)
			sort.Slice(ob.Bids, func(i, j int) bool {
				if ob.Bids[i].Price == ob.Bids[j].Price {
					return ob.Bids[i].Timestamp.Before(ob.Bids[j].Timestamp)
				}
				return ob.Bids[i].Price > ob.Bids[j].Price
			})
		}

	} else if order.Type == Sell {
		// Try to match with Bids (sorted descending: index 0 is highest bid)
		for i := 0; i < len(ob.Bids) && order.Quantity > 0; {
			bid := ob.Bids[i]
			if order.Price <= bid.Price {
				// We have a match!
				matchQty := order.Quantity
				if bid.Quantity < matchQty {
					matchQty = bid.Quantity
				}

				trade := Trade{
					BuyerOrderID:  bid.ID,
					SellerOrderID: order.ID,
					Price:         bid.Price, // matching happens at the maker's price
					Quantity:      matchQty,
					Timestamp:     time.Now(),
				}

				matchedTrades = append(matchedTrades, trade)
				ob.Trades = append(ob.Trades, trade)

				order.Quantity -= matchQty
				ob.Bids[i].Quantity -= matchQty

				if ob.Bids[i].Quantity == 0 {
					// Remove matched bid
					ob.Bids = append(ob.Bids[:i], ob.Bids[i+1:]...)
				} else {
					i++
				}
			} else {
				break
			}
		}

		// If quantity remains, add to Asks
		if order.Quantity > 0 {
			ob.Asks = append(ob.Asks, order)
			// Sort asks ascending (lowest ask first)
			sort.Slice(ob.Asks, func(i, j int) bool {
				if ob.Asks[i].Price == ob.Asks[j].Price {
					return ob.Asks[i].Timestamp.Before(ob.Asks[j].Timestamp)
				}
				return ob.Asks[i].Price < ob.Asks[j].Price
			})
		}
	}

	return matchedTrades
}

func main() {
	book := NewOrderBook()

	// Place Order Endpoint
	http.HandleFunc("/api/order", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		if r.Method != http.MethodPost {
			http.Error(w, `{"error": "Only POST is allowed"}`, http.StatusMethodNotAllowed)
			return
		}

		var order Order
		if err := json.NewDecoder(r.Body).Decode(&order); err != nil {
			http.Error(w, `{"error": "Invalid JSON body"}`, http.StatusBadRequest)
			return
		}

		if order.ID == "" || (order.Type != Buy && order.Type != Sell) || order.Price <= 0 || order.Quantity <= 0 {
			http.Error(w, `{"error": "Invalid order validation parameters"}`, http.StatusBadRequest)
			return
		}

		order.Timestamp = time.Now()
		trades := book.AddAndMatch(order)

		response := map[string]interface{}{
			"status": "processed",
			"trades": trades,
		}
		_ = json.NewEncoder(w).Encode(response)
	})

	// Get Order Book Endpoint
	http.HandleFunc("/api/book", func(w http.ResponseWriter, r *http.Request) {
		w.Header().Set("Content-Type", "application/json")
		if r.Method != http.MethodGet {
			http.Error(w, `{"error": "Only GET is allowed"}`, http.StatusMethodNotAllowed)
			return
		}

		book.mu.Lock()
		defer book.mu.Unlock()
		_ = json.NewEncoder(w).Encode(book)
	})

	fmt.Println("Quantum Exchange Go Matching Engine running on :8080...")
	log.Fatal(http.ListenAndServe(":8080", nil))
}
