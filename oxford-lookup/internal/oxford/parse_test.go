package oxford

import (
	"errors"
	"os"
	"path/filepath"
	"strings"
	"testing"

	"golang.org/x/net/html"
)

func TestParser(t *testing.T) {
	tests := []struct {
		name         string
		file         string
		wantAudioUK  string
		wantNumSense int
		wantErr      error
	}{
		{"has audio", "chromatic.html", "https://www.oxfordlearnersdictionaries.com/media/english/uk_pron/c/chr/chrom/chromatic__gb_1.mp3", 1, nil},
		{"has audio 1 sens no example", "chromatic.html", "https://www.oxfordlearnersdictionaries.com/media/english/uk_pron/c/chr/chrom/chromatic__gb_1.mp3", 1, nil},
		{"has audio w multiple senses with examples", "rhythm.html", "https://www.oxfordlearnersdictionaries.com/media/english/uk_pron/r/rhy/rhyth/rhythm__gb_1.mp3", 2, nil},
		{"no audio attr", "chromatic_noaudio.html", "", 1, nil},
		{"empty page", "empty.html", "", 0, ErrNoEntry},
	}

	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			filePath := filepath.Join("testdata", tt.file)
			r, err := os.Open(filePath)
			if err != nil {
				t.Fatalf("Error when opening file: %s, %v", filePath, err)
			}
			defer r.Close()

			src, err := Parse(r)

			if src.AudioUK != tt.wantAudioUK {
				t.Errorf("got %v, want %v", src.AudioUK, tt.wantAudioUK)
			}

			if len(src.Senses) != tt.wantNumSense {
				t.Errorf("got %v, want %v", src.AudioUK, tt.wantAudioUK)
			}

			if !errors.Is(err, tt.wantErr) {
				t.Errorf("got %v, want %v", err, tt.wantErr)
			}
		})
	}
}

func TestHTMLText(t *testing.T) {
	e := "Hello, my name is Thanh"
	t.Run("nested a tag", func(t *testing.T) {
		filePath := filepath.Join("testdata", "a_tag.html")
		r, err := os.Open(filePath)
		if err != nil {
			t.Fatalf("Error when opening file: %s, %v", filePath, err)
		}
		defer r.Close()

		a, err := html.Parse(r)
		if err != nil {
			ht := text(a)

			if ht != e {
				t.Errorf("got %v, want %v", ht, e)
			}
		}
	})
}

func TestHasClass(t *testing.T) {
	tests := []struct {
		name     string
		htmlText string
		want     bool
		wantErr  error
	}{
		{"has class", `<div class="sound audio_play_button pron-uk icon-audio"></div>`, true, nil},
		{"no class", `<div class="sound audio_play_button icon-audio"></div>`, false, nil},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			a, err := html.Parse(strings.NewReader(tt.htmlText))
			if err != tt.wantErr {
				t.Errorf("got %v, want %v", err, tt.wantErr)
			}
			hc := hasClass(a.FirstChild.LastChild.LastChild, "pron-uk")
			if hc != tt.want {
				t.Errorf("got %v, want %v", hc, tt.want)
			}
		})
	}
}
