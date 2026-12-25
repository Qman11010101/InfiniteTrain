using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UdonSharpEditor;

public static partial class DeckAudioBuilder
{
    public static void Verify()
    {
        Compile();
        Build();
        foreach (string route in new[] {"StOaRideTest", "StOahRideTest", "StMtRideTest"})
        {
            EditorSceneManager.OpenScene(Folder + route + ".unity");
            var deck = GameObject.Find("Deck Audio").GetComponent<DeckAudio>();
            var udon = UdonSharpEditorUtility.GetBackingUdonBehaviour(deck);
            Require(udon && udon.programSource && deck.moving && deck.latches.Length == 6);
            Require(deck.GetComponentsInChildren<AudioSource>().Length == 16);
            foreach (var source in deck.GetComponentsInChildren<AudioSource>())
                Require(source.clip && !source.playOnAwake);
            float z = deck.transform.position.z;
            Require(Mathf.Abs(z + 39.5f) < .01f);
            deck.Mix(1001, z, 1);
            Require(deck.walls.volume > .99f && deck.pressure.volume > .99f);
            deck.Mix(1100, z, 1);
            Require(deck.pressure.volume < .01f && deck.walls.volume < .01f);
            if (route == "StMtRideTest")
            {
                Require(deck.lower.volume > .99f && deck.distant.volume > .99f);
                deck.Mix(2400, z, 1);
                Require(deck.walls.volume > .99f && deck.floor.volume > .99f);
                deck.Mix(2800, z, 1);
                Require(deck.upper.volume > .99f && deck.roof.volume > .99f);
            }
            else
            {
                Require(deck.open.clip.name == (route == "StOahRideTest" ? "OpenHanging" : "Open"));
                Require(deck.open.clip.channels == 2);
                Require(deck.open.volume > .99f && deck.distant.volume < .01f);
                Require((route == "StOahRideTest" ? deck.roof : deck.floor).volume > .99f);
            }
            if (route != "StOaRideTest")
            {
                deck.Mix(route == "StMtRideTest" ? 2525 : 825, z, 1);
                Require(deck.floor.volume > .4f && deck.roof.volume > .4f);
            }
            deck.Mix(0, z, 1);
            Require(deck.floor.volume > .99f && deck.roof.volume < .01f);
            deck.Mix(0, z, 0);
            Require(deck.floor.volume == 0 && deck.body.volume == 0);
            Debug.Log("Verified deck mix " + route);
        }
    }

    static void Require(bool valid)
    {
        if (!valid) throw new System.Exception("Deck audio validation failed");
    }
}
