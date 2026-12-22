package oxford

import (
	// "fmt"
	"io"
	"slices"
	"strings"

	"golang.org/x/net/html"
)

type Sense struct {
	Definition string   `json:"definition"`
	Examples   []string `json:"examples"`
}

type Result struct {
	Word      string  `json:"word"`
	HeadWord  string  `json:"head_word"` // From Oxford's Learner Dictionary
	WordType  string  `json:"word_type"`
	IPAUK     string  `json:"ipa_uk"`
	AudioUK   string  `json:"audio_uk"`
	Senses    []Sense `json:"senses"`
	SourceURL string  `json:"source_url"`
}

func Parse(r io.Reader) (Result, error) {
	doc, err := html.Parse(r)
	result := Result{Senses: []Sense{}}
	if err != nil {
		return result, err
	}

	webtop, ok := findFirst(doc, "webtop")
	if !ok {
		return result, ErrNoEntry
	}

	headWordNode, ok := findFirst(webtop, "headword")
	if ok {
		result.HeadWord = text(headWordNode)
	}

	wordTypeNode, ok := findFirst(webtop, "pos")
	if ok {
		result.WordType = text(wordTypeNode)
	}

	phonsUKNode, ok := findFirst(webtop, "phons_br")
	if ok {
		ipaUKNode, ok := findFirst(phonsUKNode, "phon")
		if ok {
			result.IPAUK = text(ipaUKNode)
		}
		audioUKNode, ok := findFirst(phonsUKNode, "pron-uk")
		if ok {
			audioUK, ok := GetAttrValue(audioUKNode, "data-src-mp3")
			if ok {
				result.AudioUK = audioUK
			}
		}
	}

	senses, _ := findFirst(doc, "senses_multiple")
	if senses == nil {
		senses, _ = findFirst(doc, "sense_single")
	}

	if senses != nil {
		senseNodeList := findAll(senses, "sense")
		for _, senseNode := range senseNodeList {
			sense := Sense{Examples: []string{}}
			defNode, ok := findFirst(senseNode, "def")
			if ok {
				sense.Definition = text(defNode)

				exampleNode, ok := findFirst(senseNode, "examples")
				if ok {
					xNodes := findAll(exampleNode, "x")
					for _, n := range xNodes {
						sense.Examples = append(sense.Examples, text(n))
					}
				}

				if sense.Definition != "" {
					result.Senses = append(result.Senses, sense)
				}
			}
		}

	}

	return result, nil
}

func findFirst(doc *html.Node, cls string) (*html.Node, bool) {
	for n := range doc.Descendants() {
		if n.Type == html.ElementNode {
			if hasClass(n, cls) {
				return n, true
			}
		}
	}

	return nil, false
}

func findAll(doc *html.Node, cls string) []*html.Node {
	var nodeList []*html.Node
	for n := range doc.Descendants() {
		if n.Type == html.ElementNode {
			if hasClass(n, cls) {
				nodeList = append(nodeList, n)
			}
		}
	}
	return nodeList
}

func hasClass(n *html.Node, clsName string) bool {
	val, ok := GetAttrValue(n, "class")
	if !ok {
		return false
	}
	return slices.Contains(strings.Fields(val), clsName)
}

func text(n *html.Node) string {
	var t []string

	for n := range n.Descendants() {
		if n.Type == html.TextNode {
			t = append(t, strings.Fields(n.Data)...)
		}
	}
	return strings.Join(t, " ")
}

func GetAttrValue(n *html.Node, key string) (string, bool) {
	for _, a := range n.Attr {
		if a.Key == key {
			return a.Val, true
		}
	}
	return "", false
}
