(() => {
  interface Author {
    handle: string;
    change_url: string;
  }

  interface Collection {
    id: number;
    change_url: string;
  }

  interface Picture {
    id: number;
    author: Author;
    collection: Collection;
    url: string;
    change_url: string;
    tags: string[];
    recommended_tags: string[];
  }

  interface PictureBatch {
    results: Picture[];
    next: string | null;
    count: number;
  }

  const getElement = <T extends HTMLElement>(id: string): T => {
    const element = document.getElementById(id);
    if (!element) {
      throw new Error(`Element with id "${id}" not found`);
    }
    return element as T;
  };

  const getCsrfToken = (): string => {
    const cookie = document.cookie.split("; ").find((row) => row.startsWith("csrftoken="));
    return cookie ? decodeURIComponent(cookie.split("=")[1]) : "";
  };

  const image = getElement<HTMLImageElement>("slideshow-image");
  const stage = getElement<HTMLDivElement>("slideshow-stage");
  const empty = getElement<HTMLDivElement>("slideshow-empty");
  // breadcrumbs
  const authorCrumb = getElement<HTMLAnchorElement>("author-crumb");
  const activeTagCrumbContainer = getElement<HTMLSpanElement>("active-tag-crumb-container");
  const activeTagCrumb = getElement<HTMLSpanElement>("active-tag-crumb");
  const clearTag = getElement<HTMLAnchorElement>("clear-tag");
  const collectionCrumb = getElement<HTMLAnchorElement>("collection-crumb");
  const pictureCrumb = getElement<HTMLAnchorElement>("picture-crumb");
  // controls
  const previousButton = getElement<HTMLButtonElement>("previous");
  const nextButton = getElement<HTMLButtonElement>("next");
  const playButton = getElement<HTMLButtonElement>("play-pause");
  const fullscreenButton = getElement<HTMLButtonElement>("fullscreen");
  // tags
  const hashtagsContainer = getElement<HTMLDivElement>("hashtags");
  const params = new URLSearchParams(window.location.search);
  const activeTag = params.get("tag");
  // tags recommendations
  const recommendationsContainer = getElement<HTMLDivElement>("tag-recommendations");
  const addTagForm = getElement<HTMLFormElement>("add-tag-form");
  const addTagInput = getElement<HTMLInputElement>("new-tag");
  const addTagButton = getElement<HTMLButtonElement>("add-tag-button");
  // add tags
  const addTagUrlPrefixElement = getElement<HTMLScriptElement>("add-tag-url");
  const addTagUrlPrefix: string = JSON.parse(addTagUrlPrefixElement.textContent);
  // batch fetching
  const slideshowBatchUrlElement = getElement<HTMLScriptElement>("slideshow-batch-url");
  let batchUrl: string = JSON.parse(slideshowBatchUrlElement.textContent);
  const INTERVAL = 7500;

  let pictures: Picture[] = [];
  let tagRecommendations: string[] = [];
  let current = 0;
  let timer: number | undefined;
  let loadingPromise: Promise<void> | null = null;
  let playing = true;
  let total = 0;

  if (activeTag) {
    clearTag.href = window.location.pathname;
    activeTagCrumb.textContent = activeTag;
    activeTagCrumbContainer.hidden = false;
  } else {
    activeTagCrumbContainer.hidden = true;
  }

  const loadBatch = async (): Promise<void> => {
    if (loadingPromise) return loadingPromise;

    loadingPromise = (async (): Promise<void> => {
      try {
        const url = new URL(batchUrl, window.location.origin);
        if (activeTag) {
          url.searchParams.set("tags", activeTag);
        }
        const response = await fetch(url);
        if (!response.ok) {
          throw new Error("Could not load pictures");
        }
        const data: PictureBatch = await response.json();
        pictures.push(...data.results);
        if (data.next) {
          batchUrl = data.next;
        }
        total = data.count;
        preloadNext();
      } catch (error: unknown) {
        console.error(error);
        empty.textContent = "Could not load pictures. Please refresh.";
      }
    })();
    try {
      await loadingPromise;
    } finally {
      loadingPromise = null;
    }
  };

  const preloadNext = (): void => {
    const next = pictures[current + 1];
    if (next) {
      const preload = new Image();
      preload.src = next.url;
    }
  };

  const addTagToPicture = async (picture: Picture, tag: string): Promise<boolean> => {
    try {
      const url = new URL(`${picture.id}/tags/`, new URL(addTagUrlPrefix, window.location.origin));
      const response = await fetch(url, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRFToken": getCsrfToken(),
        },
        body: JSON.stringify({ tag }),
      });
      if (!response.ok) {
        throw new Error(`Could not add tag "${tag}"`);
      }
      // Update the local picture so the UI reflects the change.
      if (!picture.tags.some((existing) => existing.toLowerCase() === tag.toLowerCase())) {
        picture.tags.push(tag);
      }
      // Refresh the hashtags if this is still the displayed picture.
      if (pictures[current] === picture) {
        renderHashtags(picture.tags);
        renderTagRecommendations(picture);
      }
      return true;
    } catch (error) {
      console.error(error);
      return false;
    }
  };

  const renderHashtags = (tags: string[]): void => {
    try {
      hashtagsContainer.replaceChildren();
      tags.forEach((tag) => {
        const link = document.createElement("a");
        const url = new URL(window.location.href);
        url.searchParams.set("tag", tag);
        link.href = url.pathname + url.search;
        link.textContent = `#${tag}`;
        link.className = "text-primary-600 hover:underline mr-2";
        hashtagsContainer.appendChild(link);
      });
    } catch (error) {
      console.error(error);
    }
  };

  const renderTagRecommendations = (picture: Picture): void => {
    recommendationsContainer.replaceChildren();
    tagRecommendations.forEach((tag) => {
      const button = document.createElement("button");
      button.type = "button";
      button.textContent = `+ ${tag}`;
      button.className = "slideshow-button";
      // Don't offer tags the picture already has.
      if (picture.tags.some((existing) => existing.toLowerCase() === tag.toLowerCase())) {
        button.disabled = true;
      }
      button.addEventListener("click", async () => {
        button.disabled = true;
        const success = await addTagToPicture(picture, tag);
        if (!success) {
          button.disabled = false;
        }
      });
      recommendationsContainer.appendChild(button);
    });
  };

  const show = async (index: number): Promise<void> => {
    if (index >= pictures.length - 5) {
      loadBatch();
    }
    if (index >= pictures.length) {
      await loadBatch();
    }
    if (!pictures.length) return;
    current = (index + pictures.length) % pictures.length;
    const picture = pictures[current];
    image.src = picture.url;
    authorCrumb.textContent = picture.author.handle;
    authorCrumb.href = picture.author.change_url;
    collectionCrumb.textContent = "Collection " + picture.collection.id;
    collectionCrumb.href = picture.collection.change_url;
    pictureCrumb.textContent = "Picture " + picture.id;
    pictureCrumb.href = picture.change_url;
    tagRecommendations = picture.recommended_tags;
    renderHashtags(picture.tags);
    renderTagRecommendations(picture);
    image.hidden = false;
    empty.hidden = true;
    addTagInput.value = "";
    preloadNext();
  };

  const resetTimer = (): void => {
    if (!playing) return;

    clearInterval(timer);
    timer = setInterval(next, INTERVAL);
  };

  const next = async (): Promise<void> => {
    if (current + 1 >= pictures.length) {
      await loadBatch();
    }
    if (current + 1 < pictures.length) {
      show(current + 1);
    }
    resetTimer();
  };

  const previous = (): void => {
    if (current > 0) {
      show(current - 1);
    }
    resetTimer();
  };

  const pause = (): void => {
    clearInterval(timer);
    timer = undefined;
    playing = false;
    playButton.textContent = "Play";
  };

  const play = (): void => {
    if (timer) return;
    playing = true;
    playButton.textContent = "Pause";
    timer = setInterval(next, INTERVAL);
  };

  const togglePlay = (): void => {
    playing ? pause() : play();
  };

  const toggleFullscreen = async (): Promise<void> => {
    try {
      if (!document.fullscreenElement) {
        await stage.requestFullscreen();
      } else {
        await document.exitFullscreen();
      }
    } catch (error) {
      console.error("Fullscreen unavailable:", error);
    }
  };

  previousButton.addEventListener("click", previous);
  nextButton.addEventListener("click", next);
  playButton.addEventListener("click", togglePlay);
  fullscreenButton.addEventListener("click", toggleFullscreen);
  addTagForm.addEventListener("submit", async (event: SubmitEvent) => {
    event.preventDefault();
    const tag = addTagInput.value.trim();
    if (!tag || !pictures[current]) {
      return;
    }
    addTagInput.disabled = true;
    addTagButton.disabled = true;
    try {
      const success = await addTagToPicture(pictures[current], tag);
      if (success) {
        addTagInput.value = "";
      }
    } finally {
      addTagInput.disabled = false;
      addTagButton.disabled = false;
      addTagInput.focus();
    }
  });
  document.addEventListener("keydown", (event: KeyboardEvent) => {
    if (event.target instanceof Element && event.target.matches("input, textarea, select")) {
      return;
    }
    switch (event.key) {
      case "ArrowRight":
        next();
        break;
      case "ArrowLeft":
        previous();
        break;
      case " ":
        event.preventDefault();
        togglePlay();
        break;
      case "f":
      case "F":
        toggleFullscreen();
        break;
    }
  });

  image.addEventListener("error", () => {
    empty.hidden = false;
    empty.textContent = "Unable to load this image. Skipping...";
    next();
  });

  document.addEventListener("visibilitychange", () => {
    if (document.hidden && playing) {
      clearInterval(timer);
      timer = undefined;
    } else if (!document.hidden && playing) {
      play();
    }
  });

  const init = async (): Promise<void> => {
    await loadBatch();
    if (!pictures.length) {
      empty.textContent = "No pictures found.";
      pause();
      return;
    }
    await show(0);
    play();
  };

  init();
})();
