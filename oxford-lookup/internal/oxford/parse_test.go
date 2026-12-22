package oxford

import (
	"os"
	"path/filepath"
	"reflect"
	"testing"

	"golang.org/x/net/html"
	"golang.org/x/net/html/atom"
)

func TestParser(t *testing.T) {
	tests := []struct {
		name    string
		file    string
		want    Result
		wantErr error
	}{
		{
			"has audio", "chromatic.html",
			Result{
				HeadWord: "chromatic",
				WordType: "adjective",
				IPAUK:    "/krəˈmætɪk/",
				AudioUK:  "https://www.oxfordlearnersdictionaries.com/media/english/uk_pron/c/chr/chrom/chromatic__gb_1.mp3",
				Senses: []Sense{{
					Definition: "of the chromatic scale , a series of musical notes that rise and fall in semitones",
					Examples:   []string{},
				}},
			},
			nil,
		},
		{
			"has audio", "rhythm.html",
			Result{
				HeadWord: "rhythm",
				WordType: "noun",
				IPAUK:    "/ˈrɪðəm/",
				AudioUK:  "https://www.oxfordlearnersdictionaries.com/media/english/uk_pron/r/rhy/rhyth/rhythm__gb_1.mp3",
				Senses: []Sense{
					{
						Definition: "a strong, regular repeated pattern of sounds or movements",
						Examples:   []string{"to dance to the rhythm of the music", "I listened to the steady rhythm of her breathing.", "music with a fast/slow/steady rhythm", "I love these jazz rhythms.", "abnormal heart rhythms", "He can't seem to play in rhythm.", "The boat rocked up and down in rhythm with the sea.", "a dancer with a natural sense of rhythm (= the ability to move in time to a fixed beat)"},
					}, {
						Definition: "a regular pattern of changes or events",
						Examples:   []string{"the rhythm of the seasons", "biological/body rhythms", "Lack of sleep can upset your daily rhythm.", "You'll soon get into a rhythm."},
					},
				},
			},
			nil,
		},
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
			if err != nil {
				t.Fatalf("Error when parsing html file: %s, %v", filePath, err)
			}
			if !reflect.DeepEqual(tt.want, src) {
				t.Errorf("Result not as expected, \n\tgot: \t%s \n\texpect: \t%s", src, tt.want)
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
			t.Fatalf("Error when parsing html file: %s, %v", filePath, err)
		}
		ht := text(a)

		if ht != e {
			t.Errorf("got %v, want %v", ht, e)
		}
	})
}

func TestHasClass(t *testing.T) {
	tests := []struct {
		name  string
		class string
		want  bool
	}{
		{"has class", "sound audio_play_button pron-uk icon-audio", true},
		{"no class", "sound audio_play_button icon-audio", false},
		{"double space newline", "sound  pron-uk \nicon-audio", true},
		{"prefix not match", "sound hpron-uk icon-audio", false},
	}
	for _, tt := range tests {
		t.Run(tt.name, func(t *testing.T) {
			node := &html.Node{
				Type:     html.ElementNode,
				DataAtom: atom.Div,
				Attr:     []html.Attribute{{Key: "class", Val: tt.class}},
			}
			hc := hasClass(node, "pron-uk")
			if hc != tt.want {
				t.Errorf("got %v, want %v", hc, tt.want)
			}
		})
	}
}
