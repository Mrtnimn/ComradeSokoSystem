import { getCloudinaryUrl } from './format';

// Swap these 4 Cloudinary URLs when you upload student/campus lifestyle photos
// to your Cloudinary Media Library (e.g. comradesoko/site/).
const RAW_HOME_MEDIA = {
  heroBanner:
    'https://res.cloudinary.com/lzef0jxp/image/upload/v1797230869/people-africa-5909030.jpg',
  fresherStage:
    'https://res.cloudinary.com/lzef0jxp/image/upload/v1797229849/1000w_q95.jpg',
  midStayStage:
    'https://res.cloudinary.com/lzef0jxp/image/upload/v1797229658/dell_252014S_252001.jpg',
  leaversStage:
    'https://res.cloudinary.com/lzef0jxp/image/upload/v1797230068/Top-Small-Kitchen-Appliances.jpg',
};

export const HOME_MEDIA = {
  heroBanner: getCloudinaryUrl(RAW_HOME_MEDIA.heroBanner, { width: 1200, height: 675 }),
  fresherStage: getCloudinaryUrl(RAW_HOME_MEDIA.fresherStage, { width: 640, height: 360 }),
  midStayStage: getCloudinaryUrl(RAW_HOME_MEDIA.midStayStage, { width: 640, height: 360 }),
  leaversStage: getCloudinaryUrl(RAW_HOME_MEDIA.leaversStage, { width: 640, height: 360 }),
};
