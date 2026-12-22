package oxford

import (
	"errors"
)

var (
	ErrNotFound = errors.New("word not found")
	ErrNoEntry  = errors.New("no entry in html page")
)
