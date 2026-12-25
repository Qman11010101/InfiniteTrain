using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;
using UdonSharpEditor;

public static partial class DeckAudioBuilder
{
    const string Folder = "Assets/DeckAudioLocal/";

    [MenuItem("InfiniteTrain/Build local deck audio scenes")]
    public static void Build()
    {
        if (!AssetDatabase.LoadAssetAtPath<AudioClip>(Folder + "Body.wav"))
            throw new System.IO.FileNotFoundException("Run tools/deck_audio/render.py first.");
        if (!Application.isBatchMode && !EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
        foreach (var route in new[] {"StOaRideTest", "StOahRideTest", "StMtRideTest"})
            MakeScene(route);
        EditorSceneManager.OpenScene(Folder + "StOaRideTest.unity");
    }

    static void MakeScene(string route)
    {
        var scene = EditorSceneManager.OpenScene("Assets/Scenes/" + route + ".unity");
        var moving = GameObject.Find("Moving").transform;
        GameObject.Find("Board").SetActive(false);
        var spawn = GameObject.Find("Spawn").transform;
        var home = EditorSceneManager.OpenScene("Assets/Scenes/InfiniteTrain.unity", OpenSceneMode.Additive);
        var train = GameObject.Find("Train");
        SceneManager.MoveGameObjectToScene(train, scene);
        EditorSceneManager.CloseScene(home, true);
        var deck = train.transform.Find("Car3/Deck Audio").GetComponent<DeckAudio>();
        deck.moving = moving;
        spawn.position = deck.transform.position + Vector3.down * 1.4f;

        deck.openStart = deck.openEnd = deck.abyssStart = deck.abyssEnd = 0;
        deck.lowerStart = deck.lowerEnd = deck.upperStart = deck.upperEnd = 0;
        foreach (Transform marker in moving)
        {
            float z = marker.localPosition.z;
            switch (marker.name)
            {
                case "transition_st_to_oah_50m": deck.abyssStart = z; break;
                case "transition_st_to_oa_50m": deck.openStart = z; break;
                case "transition_oah_to_st_50m": deck.abyssEnd = z; break;
                case "transition_oa_to_st_50m": deck.openEnd = z; break;
                case "transition_st_to_mt_50m": deck.lowerStart = z; break;
                case "transition_mt_to_st_50m": deck.lowerEnd = z; break;
                case "transition_st_to_mth_50m": deck.upperStart = z; break;
                case "transition_mth_to_st_50m": deck.upperEnd = z; break;
            }
        }
        if (deck.openEnd <= 0 && deck.abyssEnd <= 0 && deck.upperEnd <= 0) throw new System.Exception("No route markers");
        DeckClipBinding.Bind(deck.transform);
        UdonSharpEditorUtility.CopyProxyToUdon(deck);
        if (!EditorSceneManager.SaveScene(scene, Folder + route + ".unity", true))
            throw new System.Exception("Could not save preview");
        Debug.Log($"Deck preview {route} at {spawn.position}, ends {deck.openEnd}/{deck.abyssEnd}/{deck.lowerEnd}/{deck.upperEnd}");
    }
}
