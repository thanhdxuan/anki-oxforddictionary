package oxford

import (
	"errors"
)

var (
	ErrNotFound   = errors.New("word not found")
	ErrNoEntry    = errors.New("no entry in html page")
	ErrNoAudio    = errors.New("no UK audio on page")
	ErrNoSenses   = errors.New("no senses on page")
	ErrNoIPAUK    = errors.New("no IPA UK on page")
	ErrNoWordType = errors.New("no word type on page")
)
